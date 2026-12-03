"""ASDM 超级管理门户页面对象。

超管站点与普通用户同域名、不同路径（/portal/），菜单与权限不同，
单独封装页面对象，避免污染普通用户的 ToolsetsPage。
"""

import re

from playwright.sync_api import Page, expect

from pages.base_page import BasePage


class AdminPage(BasePage):
    path = ""  # base_url 已指向 /portal/，这里不再拼接子路径

    def __init__(self, page: Page, base_url: str) -> None:
        super().__init__(page, base_url)

    def expect_portal_loaded(self) -> None:
        """断言已登录到超管门户（URL 路径含 /portal/）。"""
        expect(self.page).to_have_url(re.compile(r"/portal/"))
