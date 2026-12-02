# ============================================================
# 配置读取模块
# ============================================================
# 职责：
#   1. 从环境变量 TEST_ENV 读取运行环境（由 run.ps1 的 -Env 参数设置）
#   2. 根据环境从 config.ini 读取对应段的 base_url / email / password
#   3. 暴露模块级常量，供其他代码直接 import：
#        ENV / BASE_URL / EMAIL / PASSWORD / DEFAULT_TIMEOUT_MS / ORG_NAME
#
# 用法（其他代码）：
#   from config.read_config import EMAIL, PASSWORD, BASE_URL
#
# 环境说明：
#   test1 / test2 / sit 测试环境（可跑增删改查），saas 生产环境（只跑 query）
# ============================================================

import configparser
import os

CONFIG_PATH = os.path.join(os.path.dirname(__file__), "config.ini")
DEFAULT_ENV = "test2"


def get_env() -> str:
    """从环境变量 TEST_ENV 读取运行环境，未设置时默认 test2。"""
    return os.getenv("TEST_ENV", DEFAULT_ENV)


def load_section(env: str) -> configparser.SectionProxy:
    """按环境名读取 config.ini 对应段；未知环境回退 test2。"""
    cfg = configparser.ConfigParser()
    cfg.read(CONFIG_PATH, encoding="utf-8")
    if env not in cfg.sections():
        env = DEFAULT_ENV
    return cfg[env]


ENV = get_env()
_SECTION = load_section(ENV)

BASE_URL = _SECTION["base_url"]
EMAIL = _SECTION["email"]
PASSWORD = _SECTION["password"]
DEFAULT_TIMEOUT_MS = int(_SECTION.get("timeout_ms", "30000"))
# 组织项目用例的目标组织；留空表示由用例取控制台导航里的第一个组织
ORG_NAME = _SECTION.get("org_name", "")
print(f"当前运行环境：{ENV}")
print(f"BASE_URL: {BASE_URL}")
print(f"EMAIL: {EMAIL}")
print(f"PASSWORD: {PASSWORD}")
print(f"DEFAULT_TIMEOUT_MS: {DEFAULT_TIMEOUT_MS}")
print(f"ORG_NAME: {ORG_NAME}")
