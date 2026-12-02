# ============================================================
# 公共 conftest.py —— 作用于 tests/ 目录及其所有子目录
# ============================================================
# 作用：提供"全局公共"的 fixture 和 hook（所有用例都能用，不限于 ASDM）：
#   1. base_url fixture          —— 覆盖 pytest-playwright 的 base_url，来自 read_config
#   2. _apply_timeout            —— autouse，每条用例自动设置超时
#   3. pytest_collection_modifyitems —— saas 环境自动跳过非 query 用例
#   4. pytest_runtest_makereport hook —— 失败时把页面截图附加到 Allure 报告
# ============================================================

"""测试公共 fixture：把配置与全局能力注入用例。"""

import pytest
from playwright.sync_api import Page

import allure

from config.read_config import BASE_URL, DEFAULT_TIMEOUT_MS, ENV


@pytest.fixture(scope="session")
def base_url() -> str:
    """覆盖 pytest-playwright 的 base_url；须为 session，与其 browser_context_args 作用域一致。"""
    return BASE_URL


@pytest.fixture(scope="session")
def browser_context_args(browser_context_args):
    """覆盖 pytest-playwright 的浏览器上下文参数。

    平台界面跟随浏览器 locale 渲染（同一环境可切换 CN/EN），而页面对象
    全部按中文文案定位，故显式固定为 zh-CN，避免默认 en-US 导致登录表单定位失败。
    """
    return {**browser_context_args, "locale": "zh-CN"}


@pytest.fixture(autouse=True)
def _apply_timeout(page: Page) -> None:
    """autouse：每条用例自动设置默认超时，无需在用例中声明。"""
    page.set_default_timeout(DEFAULT_TIMEOUT_MS)


def pytest_collection_modifyitems(config, items):
    """生产环境(saas)自动跳过未打 query 标记的用例（增删改只允许在测试环境跑）。"""
    if ENV == "saas":
        skip = pytest.mark.skip(reason="生产环境只执行 query 标记的只读用例")
        for item in items:
            if "query" not in item.keywords:
                item.add_marker(skip)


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
