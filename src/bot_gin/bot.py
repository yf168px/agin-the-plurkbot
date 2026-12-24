import os, re, json, time, logging
from typing import List, Dict, Any, Tuple
import urllib.request

from plurk_oauth import PlurkAPI
from dotenv import load_dotenv

logger = logging.getLogger(__name__)
load_dotenv()

class BotGin:
    def __init__(self, config: Dict[str, Any], model: Any):
        self.cfg = config.get("plurk", {})
        self.model = model

        self.plurk = PlurkAPI(os.getenv("APP_KEY"), os.getenv("APP_SECRET"))
        self.plurk.authorize(os.getenv("ACCESS_TOKEN"), os.getenv("ACCESS_TOKEN_SECRET"))

        # 取得河道
        comet = self.plurk.callAPI('/APP/Realtime/getUserChannel')
        self.comet_channel = comet.get('comet_server') + "&new_offset=%d"
        self.jsonp_re = re.compile(r'CometChannel.scriptCallback\((.+)\);\s*')
        self.new_offset = -1     # offset = -1 means waiting for data to be posted

        self.friend_list = list()

    def _set_friend_list(self):
        """
        更新本地好友清單
        """
        try:
            data = self.plurk.callAPI('/APP/FriendsFans/getCompletion')

            if data is not None:
                for user in data:
                    if not user in self.friend_list:
                        self.friend_list.append(user)
                        logger.info(f"新增好友：{user}")

        except Exception as e:
            logger.warning(f"setFriendList err: {e}")

    def _auth(self):
        self.plurk.authorize(os.getenv("ACCESS_TOKEN"), os.getenv("ACCESS_TOKEN_SECRET"))
        comet = self.plurk.callAPI('/APP/Realtime/getUserChannel')

        try:
            self.comet_channel = comet.get('comet_server') + "&new_offset=%d"

        except Exception as e:
            logger.warning(f"Got exception when running auth: {e}")

    def init_api(self) -> (Any | None):
        """
        初始化，同意所有加友邀請
        """
        self._auth()

        try:
            self.plurk.callAPI('/APP/Alerts/addAllAsFriends')
            self._set_friend_list()
            req = urllib.request.urlopen(self.comet_channel % self.new_offset, timeout=50)
            rawdata = req.read()
            match = self.jsonp_re.match(rawdata.decode('ISO-8859-1'))
            return match
        
        except urllib.error.URLError as e:
            logger.warning(f"Plurk API 請求失敗: {e}")
        
        except TimeoutError as e:
            logger.warning(f"Timeout: {e}")
        
        except (KeyboardInterrupt, SystemExit):
            logger.info("關閉阿金")
            os._exit(0)
        
        return None

    def _find_target_response(self, res_list: List[Dict[str, str]], res_id: int) -> str | None:
        """
        透過 response_id 找到噗文內的回應
        """
        for res in res_list:
            if res['id'] == res_id:
                return f"<提及>{res.get("content_raw", "").replace("@gin_the_golden:", "")}\nposted at {res.get("posted", "")}"
        return None

    def _response_plurk(self, pid: int, bot_content: str):
        """
        在指定噗文送出回覆
        """
        self.plurk.callAPI(
            '/APP/Responses/responseAdd', 
            {
                'plurk_id': pid, 
                'content': bot_content, 
                'qualifier': ':'
            }
        )

    def _handle_url(self, raw_content: str) -> str:
        """
        將內容中的 URL 替換為文字
        """
        contents = raw_content.split()

        for idx, content in enumerate(contents):
            if content.startswith("http"):
                if content.endswith((".png", ".jpg", ".gif", ".jpeg")):
                    contents[idx] = "(image)"
                
                else:
                    contents[idx] = "(url)"

        return " ".join(contents)

    def _deal_content(self, pid: int, user_content: str, is_admin: bool, is_tester: bool, p: Any, user_nick_name: str):
        """
        處理並送出回覆內容
        """
        clean_content = re.sub(r'\s*\[[^\[\]]*\]', "", user_content)
        handled_content = self._handle_url(clean_content)

        logger.info(f"噗文 id: {pid}/ 使用者 id: {user_nick_name}/ 內容: {handled_content}")
        logger.info(f"is admin: {is_admin}/ is tester: {is_tester}")

        if is_admin or is_tester:
            if handled_content.find("汪") != -1:
                response = "汪汪"

            else:
                response = self.model.send_to_model(handled_content.strip())

            if response:
                if user_nick_name:
                    bot_content = f"@{user_nick_name}: {response}"
                else:
                    bot_content = response

                try:
                    self._response_plurk(pid, bot_content.strip())
                    logger.info(f"已成功送出回覆")

                except Exception as e:
                    logger.warning(f"傳送回覆時遇到錯誤：{e}")

            else:
                self._response_plurk(pid, "發生未預期的錯誤，請稍後再嘗試。")

    def response_new_plurk(self, msgs: List[Dict[str, Any]]):
        """
        檢查新噗文並留言
        """
        if msgs:
            for msg in msgs:
                is_admin = False
                is_tester = False
                pid = msg.get('plurk_id')

                if msg.get("type") == "new_plurk" and not msg.get("anonymous"):
                    try:
                        user_id_int = msg['user_id']
                        user_id = str(user_id_int)
                        user_data = msg.get("user", {}).get(user_id, {})
                        user_nick_name = user_data.get('nick_name', None) 

                    except Exception as e:
                        logger.warning(f"Got error: {str(e)}")
                        continue
                    
                    # print(json.dumps(msg, indent=2, ensure_ascii=False))
                    
                    if user_id == self.cfg.get("gin_id"):
                        logger.warning("阿金抓到自己的噗文")
                        continue            
                    
                    if user_id not in self.friend_list:
                        logger.warning("使用者非好友，跳過")
                        continue     
                       
                    logger.info("抓到好友的新噗文")
                    user_content = f"<貼文> {msg.get("content_raw", "")}\nposted at {msg.get("posted", "")}"

                    if user_id == self.cfg.get("admin_id", ""):
                        is_admin = True

                    if user_id in self.cfg.get("test_user_ids", []):
                        is_tester = True

                    self._deal_content(
                        pid=pid, 
                        user_content=user_content, 
                        is_admin=is_admin, 
                        is_tester=is_tester, 
                        p="", 
                        user_nick_name=user_nick_name
                    )

    def response_mentioned(self):
        """
        檢查是否有被提及，並回覆提及留言
        """
        plurks = self.plurk.callAPI('/APP/Alerts/getActive')
        if plurks is not None:
            for plurk in plurks:
                if plurk is not None:
                    if plurk['type'] == "mentioned":
                        logger.info(f"被 {plurk['from_user']["nick_name"]} 提及")

                        if str(plurk["from_user"]["id"]) not in self.friend_list:
                            logger.warning("使用者非好友，跳過")
                            continue

                        is_admin = False
                        is_tester = False
                        
                        res_id = plurk['response_id']
                        pid = plurk['plurk_id']
                        res_json = self.plurk.callAPI('/APP/Responses/get', {'plurk_id': pid})

                        # print(json.dumps(res_json, indent=2, ensure_ascii=False))

                        if res_id and res_json is not None:
                            res_list = res_json['responses']
                            target_response = self._find_target_response(res_list, res_id)

                            if target_response:
                                if str(plurk["from_user"]["id"]) == self.cfg.get("admin_id", ""):
                                    is_admin = True

                                if str(plurk["from_user"]["id"]) in self.cfg.get("test_user_ids", []):
                                    is_tester = True

                            self._deal_content(
                                pid=pid, 
                                user_content=target_response, 
                                is_admin=is_admin, 
                                is_tester=is_tester,
                                p=plurk, 
                                user_nick_name=plurk['from_user']["nick_name"]
                            )