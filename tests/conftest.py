# ============================================================
# 公共 conftest.py —— 作用于 tests/ 目录及其所有子目录
# ============================================================
# 作用：提供"全局公共"的 fixture 和 hook（所有用例都能用，不限于 ASDM）：
#   1. base_url fixture          —— 覆盖 pytest-playwright 的 base_url，来自 read_config
#   2. 登录态三件套              —— prepare_storage_state / browser_context_args / logged_in_page
#   3. _apply_timeout            —— autouse，每条用例自动设置超时
#   4. pytest_collection_modifyitems —— 按环境过滤用例：
#      saas 只跑 query；sit / sit-admin 按 asdm_admin 目录隔离
#   5. pytest_runtest_makereport hook —— 失败时把页面截图附加到 Allure 报告
# ============================================================

"""测试公共 fixture：把配置与全局能力注入用例。"""

from pathlib import Path

import pytest
from playwright.sync_api import Browser, Page, TimeoutError as PlaywrightTimeoutError

import allure

from config.read_config import BASE_URL, DEFAULT_TIMEOUT_MS, EMAIL, ENV, PASSWORD
from pages.asdm.login_page import LoginPage
from utils.storage_state_manager import (
    AUTH_FLOW_URL_RE,
    LOGGED_IN_URL_RE,
    STATE_CHECK_TIMEOUT_MS,
    is_logged_in_page,
    is_storage_state_valid,
    login_and_save_state,
    save_storage_state,
    storage_state_path,
)


@pytest.fixture(scope="session")
def base_url() -> str:
    """覆盖 pytest-playwright 的 base_url；须为 session，与其 browser_context_args 作用域一致。"""
    return BASE_URL


@pytest.fixture(scope="session")
def prepare_storage_state(browser: Browser, base_url: str) -> Path:
    """准备当前环境的登录态文件：存在且有效则复用，否则重新登录并保存。

    sit 与 sit-admin 各自生成独立 state 文件（按 ENV 名隔离），互不污染。
    """
    state_path = storage_state_path(ENV)
    if is_storage_state_valid(browser, base_url, state_path):
        return state_path
    return login_and_save_state(browser, base_url, EMAIL, PASSWORD, state_path)


@pytest.fixture(scope="session")
def browser_context_args(browser_context_args: dict, prepare_storage_state: Path) -> dict:
    """浏览器上下文：加载登录态 + 固定中文 locale。

    - storage_state：复用当前环境的登录态，避免重复登录
    - locale=zh-CN：平台页面对象全部按中文文案定位，避免默认 en-US 导致定位失败
    """
    context_args = browser_context_args.copy()
    context_args["storage_state"] = str(prepare_storage_state)
    context_args["locale"] = "zh-CN"
    return context_args


@pytest.fixture
def logged_in_page(page: Page, base_url: str, prepare_storage_state: Path) -> Page:
    """每条用例独立上下文：加载 storageState 后跳过登录；失效时重登并刷新 state。"""
    page.goto(base_url, wait_until="domcontentloaded", timeout=DEFAULT_TIMEOUT_MS)
    try:
        page.wait_for_url(AUTH_FLOW_URL_RE, timeout=STATE_CHECK_TIMEOUT_MS)
    except PlaywrightTimeoutError:
        # 页面未落到可判断的 URL，按失效处理
        pass
    if not is_logged_in_page(page):
        login = LoginPage(page, base_url)
        login.open()
        login.login(EMAIL, PASSWORD)
        page.wait_for_url(LOGGED_IN_URL_RE, timeout=DEFAULT_TIMEOUT_MS)
        save_storage_state(page.context, prepare_storage_state)
    return page


@pytest.fixture(autouse=True)
def _apply_timeout(page: Page) -> None:
    """autouse：每条用例自动设置默认超时，无需在用例中声明。"""
    page.set_default_timeout(DEFAULT_TIMEOUT_MS)


def pytest_collection_modifyitems(config, items):
    """按环境控制用例执行范围，防止不同权限环境互相串跑。

    - saas：只跑 query 标记用例，且跳过超管用例
    - sit-admin：只跑 asdm_admin 目录下的超管用例
    - test1 / test2 / sit：只跑普通用例，跳过 asdm_admin 目录
    """
    for item in items:
        path = str(item.fspath)
        is_admin = "asdm_admin" in path

        if ENV == "saas":
            if "query" not in item.keywords or is_admin:
                item.add_marker(pytest.mark.skip(reason="生产环境只执行 query 标记的只读用例"))
        elif ENV == "sit-admin":
            if not is_admin:
                item.add_marker(pytest.mark.skip(reason="sit-admin 环境只执行超管用例"))
        elif ENV in ("test1", "test2", "sit"):
            if is_admin:
                item.add_marker(pytest.mark.skip(reason="普通测试环境不执行超管用例"))


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    """pytest 生命周期 hook：用例失败(call 阶段)时把整页截图附加到 Allure。
    trace 和视频由 pytest.ini 里的 --tracing/--video 参数让 pytest-playwright 落盘。"""
    outcome = yield
    report = outcome.get_result()
    if report.when == "call" and report.failed:
        page = item.funcargs.get("page")
        if page is not None and not page.is_closed():
            allure.attach(
                page.screenshot(full_page=True),
                name="failure-screenshot",
                attachment_type=allure.attachment_type.PNG,
            )
