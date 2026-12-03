"""组织概览页（超级管理员）：新建子组织、新建项目、删除组织。

URL 形如 /org-{org_id}/_overview/summary，
页面标题即组织名，副标题含层级（顶层组织 / 第N层组织）。
"""

import re
from urllib.parse import urlsplit

from playwright.sync_api import Locator, Page, expect

from pages.base_page import BasePage


class OrgOverviewPage(BasePage):
    path = ""

    def __init__(self, page: Page, base_url: str) -> None:
        super().__init__(page, base_url)

    def open_by_id(self, org_id: str) -> None:
        """按组织 ID 打开概览页（组织页在站点根路径，不在 /portal/ 下）。"""
        parts = urlsplit(self.base_url)
        self.page.goto(f"{parts.scheme}://{parts.netloc}/org-{org_id}/_overview/summary")

    # ---------- 断言 ----------

    def expect_loaded(self, org_name: str) -> None:
        expect(self.page).to_have_url(re.compile(r"/org-[^/]+/_overview/summary"))
        expect(
            self.page.get_by_role("heading", name=org_name, level=1)
        ).to_be_visible()

    def expect_level(self, level: int) -> None:
        """断言组织层级副标题，如「组织类型 · 第5层组织」。"""
        expect(self.page.get_by_text(re.compile(rf"第\s*{level}\s*层组织"))).to_be_visible()

    def expect_top_level(self) -> None:
        expect(self.page.get_by_text(re.compile(r"顶层组织"))).to_be_visible()

    def expect_child_org_allowed(self, allowed: bool) -> None:
        """断言「新建子组织」按钮状态（5 级上限规则）。"""
        btn = self.child_org_button
        if allowed:
            expect(btn).to_be_enabled()
        else:
            expect(btn).to_be_disabled()
            expect(btn).to_have_attribute("title", re.compile(r"5\s*层"))

    # ---------- 定位器 ----------

    @property
    def child_org_button(self) -> Locator:
        return self.page.get_by_role("button", name="新建子组织")

    @property
    def new_project_button(self) -> Locator:
        return self.page.get_by_role("button", name="新建项目")

    def project_button(self, name_pattern: str) -> Locator:
        return self.page.get_by_role("button", name=re.compile(name_pattern))

    def get_project_count(self) -> int:
        """读取「所有项目 N 个项目」中的项目数。"""
        text = self.page.get_by_text(re.compile(r"所有项目\s*\d+\s*个项目")).inner_text()
        match = re.search(r"(\d+)\s*个项目", text)
        if not match:
            raise AssertionError(f"无法从文案解析项目数：{text}")
        return int(match.group(1))

    def expect_project_count(self, count: int) -> None:
        """断言项目数为期望值。"""
        expect(
            self.page.get_by_text(re.compile(rf"所有项目\s*{count}\s*个项目"))
        ).to_be_visible()

    # ---------- 操作 ----------

    def create_child_org(self, name: str, description: str = "") -> None:
        """在组织概览页创建子组织。"""
        self.child_org_button.click()
        self._fill_org_dialog(name, description)
        self._submit_dialog()
        expect(self.page.get_by_role("button", name=name, exact=True)).to_be_visible()

    def create_project(self, name: str) -> None:
        """在组织概览页创建项目。"""
        self.new_project_button.click()
        dialog = self.page.get_by_role("dialog").last
        dialog.get_by_role("textbox", name="请输入项目名称").fill(name)
        dialog.get_by_role("button", name="创建项目", exact=True).click()
        expect(dialog).to_be_hidden()

    def open_project(self, name_pattern: str) -> None:
        """打开项目卡片进入项目页。"""
        self.project_button(name_pattern).click()

    def _fill_org_dialog(self, name: str, description: str) -> None:
        dialog = self.page.get_by_role("dialog").last
        dialog.get_by_role("textbox", name="请输入组织名称").fill(name)
        if description:
            dialog.get_by_role("textbox", name="选填", exact=False).fill(description)

    def _submit_dialog(self) -> None:
        dialog = self.page.get_by_role("dialog").last
        dialog.get_by_role("button", name="创建", exact=True).click()
        expect(dialog).to_be_hidden()
