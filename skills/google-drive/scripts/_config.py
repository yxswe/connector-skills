"""路径常量与 config.json 读写。

凭据/配置默认位于 ~/.connector-skills/google-drive/。
可用环境变量 CONNECTOR_SKILLS_HOME 覆盖（便于测试）。
"""
import json
import os
from pathlib import Path


def _home():
    override = os.environ.get("CONNECTOR_SKILLS_HOME")
    if override:
        return Path(override)
    return Path.home() / ".connector-skills"


def base_dir():
    return _home() / "google-drive"


def credentials_path():
    return base_dir() / "credentials.json"


def token_path():
    return base_dir() / "token.json"


def config_path():
    return base_dir() / "config.json"


def read_config():
    p = config_path()
    if not p.exists():
        return {}
    with open(p, "r", encoding="utf-8") as f:
        return json.load(f)


def write_config(cfg):
    base_dir().mkdir(parents=True, exist_ok=True)
    with open(config_path(), "w", encoding="utf-8") as f:
        json.dump(cfg, f, ensure_ascii=False, indent=2)


def get_root_folder_id():
    return read_config().get("root_folder_id")


def set_root_folder_id(folder_id):
    cfg = read_config()
    cfg["root_folder_id"] = folder_id
    write_config(cfg)
