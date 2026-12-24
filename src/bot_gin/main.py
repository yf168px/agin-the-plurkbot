import os, logging, yaml, time, json
from typing import List, Dict, Any, Tuple

from bot import BotGin
from model_client import ModelClient

def setup_logging():
    """
    設定日誌
    """
    # 建立存日誌的檔案路徑 log\botgin_log.log
    log_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "logs")
    os.makedirs(log_dir, exist_ok=True)
    log_file = os.path.join(log_dir, "botgin_log.log")

    formatter = logging.Formatter("[%(asctime)s] [%(levelname)s] [%(name)s] %(message)s", datefmt="%Y-%m-%d %H:%M:%S")

    root_logger = logging.getLogger()
    root_logger.setLevel(logging.INFO)

    # 輸出至終端機的 handler
    console_handler = logging.StreamHandler()
    console_handler.setLevel(logging.INFO)
    console_handler.setFormatter(formatter)

    # 寫出檔案的 handler
    file_handler = logging.FileHandler(log_file, encoding="utf-8")
    file_handler.setLevel(logging.INFO)
    file_handler.setFormatter(formatter)

    root_logger.addHandler(console_handler)
    root_logger.addHandler(file_handler)

def load_config() -> Dict[str, Any]:
    with open('config.yml', 'r') as f:
        config = yaml.safe_load(f)
    return config

if __name__ == "__main__":
    setup_logging()
    config = load_config()

    modelClient = ModelClient(config)
    botGin = BotGin(config, modelClient)

    logging.info("阿金，啟動！")
    while True:
        try:
            match = botGin.init_api()
            if match:
                rawdata = match.group(1)
            else:
                logging.warning("Miss auth")
                continue

            data = json.loads(rawdata)
            new_offset = data.get('new_offset', -1)
            msgs = data.get('data')

            botGin.response_new_plurk(msgs)

            botGin.response_mentioned()

            time.sleep(5)

        except (KeyboardInterrupt, SystemExit):
            logging.info("關閉阿金")
            os._exit(0)