import requests, logging
from typing import List, Dict, Any, Tuple

logger = logging.getLogger(__name__)

class ModelClient:
    def __init__(self, config: Dict[str, Any]):
        self.cfg = config.get("ollama")

    def send_to_model(self, user_message: str) -> str | None:
        """
        將使用者的留言內容傳送給本地模型並生成回答
        """
        payload = {
            "model": self.cfg.get("model"),
            "messages": [{
                "role": "user",
                "content": user_message
            }],
            "options": {
                "num_ctx": 2048
            },
            "stream": False
        }

        try:
            r = requests.post(url=self.cfg.get("url"), json=payload)
            r.raise_for_status()
            result = r.json()
            logger.info(f"來自阿金的回答：\n{result["message"]["content"]}")
            return result["message"]["content"].strip()
        
        except requests.exceptions.HTTPError as e:
            logger.warning(f"HTTP error occurred: {e}")
            return None
        
        except requests.exceptions.RequestException as e:
            logger.warning(f"Request error occurred: {e}")
            return None