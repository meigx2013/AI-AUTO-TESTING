"""ASDM 平台通用 fixture：登录态（所有 ASDM 页面测试共用）。"""

import pytest
from playwright.sync_api import Page

from config.read_config import EMAIL, PASSWORD
from pages.asdm.login_page import LoginPage


@pytest.fixture
def logged_in_page(page: Page, base_url: str) -> Page:
    """每条用例独立上下文：先登录，再返回已登录的 page。"""
    login = LoginPage(page, base_url)
    login.open()
    login.login(EMAIL, PASSWORD)
    page.wait_for_url("**/portal/**")
    return page
