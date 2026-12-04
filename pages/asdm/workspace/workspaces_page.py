"""智能体空间列表页：新建、编辑、搜索、删除 + 断言。"""

import re

from playwright.sync_api import Locator, Page, expect

from pages.base_page import BasePage


class WorkspacesPage(BasePage):
    path = "_workspaces/workspaces"

    @property
    def new_workspace_button(self) -> Locator:
        return self.page.get_by_role("button", name="新建智能体空间")

    def workspace_item(self, name: str) -> Locator:
        return self.page.get_by_role("heading", name=name, exact=True)

    def create_workspace(self, name: str, manual: str) -> None:
        self.new_workspace_button.click()
        dialog = self.page.get_by_role("dialog", name="新建智能体空间")
        dialog.get_by_role("textbox", name="名称 *").fill(name)
        dialog.get_by_role("textbox", name="使用手册 *").fill(manual)
        dialog.get_by_role("button", name="创建智能体空间").click()
        expect(dialog).to_be_hidden()  # 等弹窗关闭，避免遮罩挡住后续操作
        expect(self.workspace_item(name)).to_be_visible()  # 等新空间出现在列表

    def open_edit_dialog(self, name: str) -> Locator:
        """回到列表并搜索目标空间，再从行「更多」菜单打开编辑弹窗。"""
        self.open()
        self.search(name)
        row = self.page.get_by_role("row").filter(has=self.workspace_item(name))
        row.get_by_role("button").last.click()
        self.page.get_by_role("button", name="编辑", exact=True).click()
        dialog = self.page.get_by_role("dialog", name="编辑智能体空间")
        expect(dialog).to_be_visible()
        return dialog

    def edit_workspace(
        self,
        name: str,
        new_name: str,
        description: str,
        manual: str,
    ) -> None:
        """编辑智能体空间的基础信息：名称、描述、使用手册。"""
        dialog = self.open_edit_dialog(name)
        dialog.get_by_role("textbox", name="名称 *").fill(new_name)
        dialog.get_by_role("textbox", name="描述").fill(description)
        dialog.get_by_placeholder(re.compile(r"^支持 Markdown")).fill(manual)
        dialog.get_by_role("button", name="保存更改", exact=True).click()
        expect(dialog).to_be_hidden()

    def expect_workspace_fields(
        self,
        name: str,
        description: str,
        manual: str,
    ) -> None:
        """重新打开编辑弹窗，断言名称、描述、使用手册都是改后的值。"""
        dialog = self.open_edit_dialog(name)
        expect(dialog.get_by_role("textbox", name="名称 *")).to_have_value(name)
        expect(dialog.get_by_role("textbox", name="描述")).to_have_value(description)
        expect(dialog.get_by_placeholder(re.compile(r"^支持 Markdown"))).to_have_value(manual)
        dialog.get_by_role("button", name="取消", exact=True).click()
        expect(dialog).to_be_hidden()

    def search(self, keyword: str) -> None:
        self.page.get_by_role("button", name="搜索", exact=True).click()
        box = self.page.get_by_role("textbox", name="按名称或描述搜索")
        box.fill(keyword)
        box.press("Enter")
        self.page.get_by_role("button", name=f"搜索 ({keyword})").click()

    def clear_search(self) -> None:
        self.page.get_by_role("button", name="清除").click()

    def expect_search_cleared(self) -> None:
        """断言搜索条件已清除：搜索按钮恢复（无关键字）、清除按钮消失。"""
        expect(self.page.get_by_role("button", name="搜索", exact=True)).to_be_visible()
        expect(self.page.get_by_role("button", name="清除")).to_have_count(0)

    def delete_workspace(self, name: str) -> None:
        row = self.page.get_by_role("row").filter(has=self.workspace_item(name))
        row.get_by_role("button").last.click()  # 该行的"更多"按钮
        self.page.get_by_role("button", name="删除").click()  # 菜单项
        self.page.get_by_role("button", name="删除").click()  # 确认弹窗

    def expect_workspace_visible(self, name: str) -> None:
        expect(self.workspace_item(name)).to_be_visible()

    def expect_workspace_not_visible(self, name: str) -> None:
        expect(self.workspace_item(name)).to_have_count(0)

    def expect_list_layout(self) -> None:
        expect(self.new_workspace_button).to_be_visible()
        expect(self.page.get_by_role("button", name="搜索")).to_be_visible()
        expect(self.page.locator("thead")).to_contain_text("智能体空间")
