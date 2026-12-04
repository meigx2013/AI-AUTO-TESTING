"""Playwright storageState 登录态管理：路径生成、有效性校验、保存与清理。"""

import os
import re
import time
import uuid
from pathlib import Path

from playwright.sync_api import Browser, Page, TimeoutError as PlaywrightTimeoutError

from config.read_config import DEFAULT_TIMEOUT_MS
from pages.asdm.login_page import LoginPage

PROJECT_ROOT = Path(__file__).resolve().parents[1]
STATE_DIR = PROJECT_ROOT / "config" / "storage_state"

# 校验state是否仍有效时的页面等待超时；比普通用例短，避免无效state浪费太多时间
STATE_CHECK_TIMEOUT_MS = min(DEFAULT_TIMEOUT_MS, 10_000)
# state文件最大有效期（秒）；页面校验优先，这里只做粗筛
STATE_MAX_AGE_SECONDS = 8 * 60 * 60
# 已登录后的常见URL；项目根路径会跳到 /_overview/summary，不是 /portal/
LOGGED_IN_URL_RE = re.compile(r"/(?:portal|_overview|_workspaces)(?:/|$)")
# 等待页面落到任一可判断的URL：已登录页或登录页，避免无效state时等满超时
AUTH_FLOW_URL_RE = re.compile(r"/(?:signin|portal|_overview|_workspaces)(?:/|$)")


def storage_state_path(env: str, account: str = "") -> Path:
    """返回环境对应的state文件路径，多账号时拼接账号标识。"""
    filename = f"{env}_{account}.json" if account else f"{env}.json"
    return STATE_DIR / filename


def state_exists(state_path: Path) -> bool:
    """判断state文件是否存在且未明显过期。"""
    if not state_path.is_file():
        return False
    age = time.time() - state_path.stat().st_mtime
    return age <= STATE_MAX_AGE_SECONDS


def is_logged_in_page(page: Page) -> bool:
    """通过URL和登录表单判断当前页面是否处于已登录状态。"""
    if page.get_by_placeholder("请输入邮箱地址").count():
        return False
    return bool(LOGGED_IN_URL_RE.search(page.url))


def is_storage_state_valid(
    browser: Browser,
    base_url: str,
    state_path: Path,
    timeout_ms: int = STATE_CHECK_TIMEOUT_MS,
) -> bool:
    """用state创建临时上下文并访问首页，验证会话是否仍有效。"""
    if not state_exists(state_path):
        return False

    context = browser.new_context(storage_state=str(state_path), base_url=base_url)
    try:
        page = context.new_page()
        page.goto(base_url, wait_until="domcontentloaded", timeout=timeout_ms)
        try:
            page.wait_for_url(AUTH_FLOW_URL_RE, timeout=timeout_ms)
        except PlaywrightTimeoutError:
            return False
        return is_logged_in_page(page)
    except PlaywrightTimeoutError:
        return False
    finally:
        context.close()


def save_storage_state(context, state_path: Path) -> Path:
    """原子写入storageState，避免多个worker同时写同一个文件。"""
    STATE_DIR.mkdir(parents=True, exist_ok=True)
    tmp_path = state_path.with_name(f"{state_path.stem}.{uuid.uuid4().hex}.tmp")
    try:
        context.storage_state(path=str(tmp_path))
        os.replace(tmp_path, state_path)
    finally:
        if tmp_path.exists():
            tmp_path.unlink()
    return state_path


def login_and_save_state(
    browser: Browser,
    base_url: str,
    email: str,
    password: str,
    state_path: Path,
) -> Path:
    """用LoginPage完成登录，并保存登录态到state文件。"""
    context = browser.new_context(base_url=base_url)
    try:
        page = context.new_page()
        login = LoginPage(page, base_url)
        login.open()
        login.login(email, password)
        page.wait_for_url(LOGGED_IN_URL_RE, timeout=DEFAULT_TIMEOUT_MS)
        return save_storage_state(context, state_path)
    finally:
        context.close()


def clear_storage_state(state_path: Path) -> bool:
    """删除指定state文件，返回是否真的删除。"""
    if state_path.is_file():
        state_path.unlink()
        return True
    return False
