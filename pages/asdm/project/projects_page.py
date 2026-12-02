"""组织项目页：从平台控制台进入组织，创建项目并在组织设置中校验/删除。"""

import re
from urllib.parse import urlsplit

from playwright.sync_api import Locator, Page, expect

from pages.base_page import BasePage


class ProjectsPage(BasePage):
    """组织项目相关操作。

    控制台（/projects）与组织页面（/org-xxx/_overview/summary）位于站点根路径，
    不在环境配置的项目前缀下，因此统一用 site_root 拼接地址。
    """

    # 控制台首屏依赖前端异步渲染，等待关键元素可见的最长毫秒数
    RENDER_WAIT_MS = 30_000

    # 组织与项目导航中，除「展开/收起」外的第一个按钮即组织节点
    _ORG_NODE = re.compile(r"^(?!Expand$|Collapse$)")

    def __init__(self, page: Page, base_url: str) -> None:
        super().__init__(page, base_url)
        parts = urlsplit(self.base_url)
        self.site_root = f"{parts.scheme}://{parts.netloc}"

    # ---------------- 平台入口 ----------------

    @property
    def user_menu_button(self) -> Locator:
        """右上角用户菜单：banner 内含用户名段落的按钮（未登录时的「登录」按钮无此结构）。"""
        return (
            self.page.get_by_role("banner")
            .get_by_role("button")
            .filter(has=self.page.locator("p"))
        )

    def open_console(self) -> None:
        """从资源中心门户经用户菜单进入控制台（平台概览）。"""
        self.page.goto(f"{self.site_root}/portal/", wait_until="domcontentloaded")
        expect(self.user_menu_button).to_be_visible(timeout=self.RENDER_WAIT_MS)
        self.user_menu_button.click()
        self.page.get_by_role("menuitem", name="控制台管理").click()
        self.page.wait_for_url("**/projects")
        expect(self.page.get_by_role("button", name="打开组织与项目导航")).to_be_visible()

    # ---------------- 组织 ----------------

    def open_organization(self, org_name: str = "") -> None:
        """经「组织与项目导航」进入组织概览；未指定名称时取第一个组织节点。"""
        self.page.get_by_role("button", name="打开组织与项目导航").click()
        dialog = self.page.get_by_role("dialog", name="组织与项目")
        expect(dialog).to_be_visible()
        if org_name:
            org_button = dialog.get_by_role("button", name=org_name, exact=True)
        else:
            org_button = dialog.get_by_role("button", name=self._ORG_NODE).first
        org_button.click()
        self.page.wait_for_url("**/_overview/summary")
        expect(self.page.get_by_role("button", name="新建项目")).to_be_visible()

    # ---------------- 项目创建 ----------------

    def create_project(self, name: str, identifier: str = "") -> None:
        """新建项目；identifier 为空时由平台按名称自动生成标识。"""
        self.page.get_by_role("button", name="新建项目").click()
        dialog = self.page.get_by_role("dialog", name="新建项目")
        expect(dialog).to_be_visible()
        dialog.get_by_role("textbox", name="请输入项目名称").fill(name)
        if identifier:
            dialog.get_by_role("textbox", name="不填则根据名称自动生成").fill(identifier)
        dialog.get_by_role("button", name="创建项目").click()
        # 创建成功后弹窗关闭，避免后续断言读到旧列表
        expect(dialog).to_be_hidden()

    def project_card(self, name: str) -> Locator:
        """组织概览「所有项目」中的项目卡片（卡片底部带「查看项目」入口）。"""
        return (
            self.page.get_by_role("button")
            .filter(has_text=name)
            .filter(has_text="查看项目")
        )

    def expect_project_visible(self, name: str) -> None:
        expect(self.project_card(name).first).to_be_visible()

    # ---------------- 组织设置里的项目列表 ----------------

    def open_project_settings(self, keyword: str = "") -> None:
        """打开「组织单元设置 → 项目」列表；keyword 非空时按名称过滤，避免分页漏行。"""
        if "_settings" not in self.page.url:
            self.page.get_by_role("link", name="组织单元设置").click()
        self.page.get_by_role("button", name="项目", exact=True).click()
        expect(self.page.get_by_role("heading", name="组织单元设置")).to_be_visible()
        if keyword:
            self.search_projects(keyword)

    def search_projects(self, keyword: str) -> None:
        """项目列表按名称搜索（回车后生效）。"""
        box = self.page.get_by_role("textbox", name="按项目名称搜索")
        box.fill(keyword)
        box.press("Enter")

    def project_row(self, name: str) -> Locator:
        return self.page.get_by_role("row").filter(
            has=self.page.get_by_role("link", name=name, exact=True)
        )

    def expect_project_row_visible(self, name: str) -> None:
        expect(self.project_row(name)).to_be_visible()

    def expect_project_row_not_visible(self, name: str) -> None:
        expect(self.project_row(name)).to_have_count(0)

    def delete_project(self, name: str) -> None:
        """删除项目并等待行消失。

        「确认删除」弹窗没有 dialog 角色，用标题向上两级定位其容器，
        再点容器内的「删除」确认按钮。
        """
        self.project_row(name).get_by_role("button", name="删除").click()
        confirm = self.page.get_by_role("heading", name="确认删除").locator("xpath=../..")
        expect(confirm).to_contain_text(name)
        confirm.get_by_role("button", name="删除", exact=True).click()
        expect(self.project_row(name)).to_have_count(0)
