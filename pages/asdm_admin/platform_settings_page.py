"""平台级设置页（超级管理员）：组织 Tab 的导航、组织树与组织操作。

设计说明：
- 页面顶部 Tab、弹窗、菜单项均有稳定 role 语义，优先用 get_by_role。
- 组织树行无 role/treeitem 语义，唯一必要的 CSS 集中在 `_org_row()`，
  用「行容器 class + 组织名按钮」过滤，避免录制脚本里的 nth-child 脆弱路径。
"""

import re
from urllib.parse import urlsplit

from playwright.sync_api import Locator, Page, expect

from pages.base_page import BasePage


class PlatformSettingsPage(BasePage):
    path = "server/_settings"

    # 平台级设置页顶部 Tab
    TAB_ORG = "组织"
    TAB_USERS = "用户"
    TAB_RESOURCES = "资源管理"

    # 组织操作菜单项
    MENU_CREATE_CHILD = "创建子组织"
    MENU_MERGE = "合并到…"
    MENU_SET_TOP = "设为顶层组织"
    MENU_DELETE = "删除"

    def __init__(self, page: Page, base_url: str) -> None:
        super().__init__(page, base_url)

    def open(self) -> None:
        """平台级设置在站点根路径 /server/_settings，不在 /portal/ 下。

        base_url 指向 /portal/，需取站点根再拼接，不能用 BasePage.open()。
        """
        parts = urlsplit(self.base_url)
        self.page.goto(f"{parts.scheme}://{parts.netloc}/server/_settings")

    # ---------- 导航 ----------

    def open_platform_settings(self) -> None:
        """从超管控制台首页进入平台级设置（点击左侧栏链接）。"""
        self.page.get_by_role("link", name="平台级设置").click()
        self.expect_loaded()

    def back_to_home(self) -> None:
        """点击面包屑「首页」回到平台概览 /projects。"""
        self.page.get_by_role("navigation", name="Breadcrumb").get_by_role(
            "link", name="首页"
        ).click()
        expect(self.page).to_have_url(re.compile(r"/projects(?:/|$)"))

    def switch_tab(self, name: str) -> None:
        """切换平台级设置顶部 Tab，并断言 URL 的 tab 参数。"""
        self.page.get_by_role("button", name=name, exact=True).click()
        expect(self.page).to_have_url(re.compile(r"tab="))

    def open_org_tab(self) -> None:
        """进入组织 Tab，URL 参数为 ?tab=Collections。"""
        self.switch_tab(self.TAB_ORG)
        expect(self.page).to_have_url(re.compile(r"tab=Collections"))
        expect(self.page.get_by_role("heading", name="组织", level=2)).to_be_visible()

    def goto_org_tab(self) -> None:
        """直接用 URL 打开组织 Tab（任意页面可调，供 teardown 清理使用）。"""
        parts = urlsplit(self.base_url)
        self.page.goto(
            f"{parts.scheme}://{parts.netloc}/server/_settings?tab=Collections"
        )
        expect(self.page.get_by_role("heading", name="组织", level=2)).to_be_visible()

    # ---------- 断言 ----------

    def expect_loaded(self) -> None:
        expect(self.page).to_have_url(re.compile(r"/server/_settings"))
        expect(
            self.page.get_by_role("heading", name="平台级设置", level=1)
        ).to_be_visible()

    def expect_org_visible(self, name: str) -> None:
        expect(self.get_org_button(name)).to_be_visible()

    def expect_org_absent(self, name: str) -> None:
        expect(self.get_org_button(name)).to_have_count(0)

    # ---------- 组织树 ----------

    def get_org_button(self, name: str) -> Locator:
        """组织树中按精确名称定位组织按钮。"""
        return self.page.get_by_role("button", name=name, exact=True)

    def _org_row(self, name: str) -> Locator:
        """定位组织树中某个组织所在行。

        组织树无 role/treeitem 语义，用行容器 class + 组织名按钮过滤；
        这是全类唯一使用 CSS 的地方，避免 nth-child 路径。
        子组织行嵌套在父组织行内，filter(has=) 会同时匹配祖先行，取 .last（最深层）
        才是该组织自己的行，避免误点父组织的「组织操作」。
        """
        return self.page.locator("div.rounded-md.py-1.pr-1").filter(
            has=self.get_org_button(name)
        ).last

    def open_org_operations(self, name: str) -> None:
        """打开指定组织行的「组织操作」菜单。"""
        self._org_row(name).get_by_role("button", name="组织操作").click()

    def open_org_overview(self, name: str) -> None:
        """点击组织名称进入组织概览页。"""
        self.get_org_button(name).click()
        expect(self.page).to_have_url(re.compile(r"/org-[^/]+/_overview/summary"))

    def click_menu_item(self, item_name: str) -> None:
        """点击组织操作菜单中的某一项。"""
        self.page.get_by_role("menuitem", name=item_name).click()

    # ---------- 组织表单弹窗 ----------

    def open_create_top_org_dialog(self) -> None:
        """打开「创建顶层组织」弹窗。"""
        self.page.get_by_role("button", name="创建顶层组织").last.click()

    def fill_org_dialog(self, name: str, description: str = "") -> None:
        """填写组织表单：组织名称 + 描述（选填）。"""
        dialog = self.page.get_by_role("dialog").last
        dialog.get_by_role("textbox", name="请输入组织名称").fill(name)
        if description:
            dialog.get_by_role("textbox", name="选填").fill(description)

    def submit_org_dialog(self) -> None:
        """提交组织表单并关闭弹窗。"""
        dialog = self.page.get_by_role("dialog").last
        dialog.get_by_role("button", name="创建", exact=True).click()
        expect(dialog).to_be_hidden()

    def cancel_org_dialog(self) -> None:
        """取消组织表单（只读探查）。"""
        dialog = self.page.get_by_role("dialog").last
        dialog.get_by_role("button", name="取消", exact=True).click()
        expect(dialog).to_be_hidden()

    def create_top_org(self, name: str, description: str = "") -> None:
        """创建顶层组织完整流程。"""
        self.open_create_top_org_dialog()
        self.fill_org_dialog(name, description)
        self.submit_org_dialog()
        self.expect_org_visible(name)

    def expand_org(self, name: str) -> None:
        """展开组织节点，使子组织在树中可见。

        子组织在折叠的父节点下不会渲染到 DOM，必须先展开父节点才能定位/删除子组织。
        """
        row = self._org_row(name)
        expand = row.get_by_role("button", name="Expand")
        if expand.count():
            expand.click()
            expect(row.get_by_role("button", name="Collapse")).to_be_visible()

    def create_child_org_from_menu(self, parent: str, name: str, description: str = "") -> None:
        """通过组织树的「组织操作 → 创建子组织」创建子组织。

        子组织创建后父节点可能仍折叠，需展开父节点才能看到子组织。
        """
        self.open_org_operations(parent)
        self.click_menu_item(self.MENU_CREATE_CHILD)
        self.fill_org_dialog(name, description)
        self.submit_org_dialog()
        self.expand_org(parent)
        self.expect_org_visible(name)

    def open_delete_org_dialog(self, name: str) -> None:
        """打开组织删除确认弹窗（不做断言，供正常用例与 bug 用例共用）。"""
        self.open_org_operations(name)
        self.click_menu_item(self.MENU_DELETE)

    def confirm_delete_org(self, name: str) -> None:
        """在删除确认弹窗中点「确认删除」，只断言弹窗关闭。

        弹窗先异步加载「删除预览」，加载期间确认删除按钮 disabled，须先等预览加载完；
        加载完若仍有子组织/项目，按钮保持 disabled（须先删子组织与项目，自底向上）。
        """
        dialog = self.page.get_by_role("dialog").last
        loading = dialog.get_by_text("正在加载删除预览")
        if loading.count():
            loading.wait_for(state="hidden")
        expect(dialog.get_by_role("button", name="确认删除", exact=True)).to_be_enabled()
        dialog.get_by_role("button", name="确认删除", exact=True).click()
        expect(dialog).to_be_hidden()

    def delete_org(self, name: str) -> None:
        """删除组织并按正确预期断言：组织应从树中消失。

        该断言当前受 bug ASDM-SIT-001 影响会失败（删除后仍显示在树中），
        需等待产品修复；用于 teardown 清理时不调用本方法，改用 cleanup_org。
        """
        self.open_delete_org_dialog(name)
        self.confirm_delete_org(name)
        self.expect_org_absent(name)

    def cleanup_org(self, name: str) -> None:
        """清理用：删除单个组织（teardown 兜底，不验证删除功能）。

        组织需当前在树中可见（子组织须先 expand 父节点），否则按已删除跳过。
        删除按钮 disabled = 还有子组织/项目未删，confirm_delete_org 报错暴露，不静默跳过。
        删除后不刷新断言树消失（删除后前端不自动刷新，见 ASDM-SIT-001）。
        """
        if not self.get_org_button(name).count():
            return
        self.open_delete_org_dialog(name)
        self.confirm_delete_org(name)

    def open_merge_dialog(self, source: str) -> None:
        """打开「合并组织」弹窗（源组织 → 选择目标组织）。"""
        self.open_org_operations(source)
        self.click_menu_item(self.MENU_MERGE)

    def select_merge_target(self, target: str) -> None:
        """在合并弹窗中选择目标组织。

        下拉选项渲染在弹窗外的 body 层（popover），需在 page 级查找。
        """
        dialog = self.page.get_by_role("dialog").last
        dialog.get_by_role("button", name="选择目标组织…").click()
        self.page.get_by_role("option", name=target, exact=True).click()

    def get_migrate_project_count(self) -> int:
        """读取合并弹窗中「将迁移的直属项目：N 个」的数字。"""
        dialog = self.page.get_by_role("dialog").last
        text = dialog.get_by_text(re.compile(r"将迁移的直属项目：\s*\d+\s*个")).inner_text()
        match = re.search(r"(\d+)\s*个", text)
        if not match:
            raise AssertionError(f"无法解析迁移项目数：{text}")
        return int(match.group(1))

    def confirm_merge(self) -> None:
        """确认合并：点第一次「确认合并」→ 二次确认弹窗再点「确认合并」。"""
        dialog = self.page.get_by_role("dialog").last
        dialog.get_by_role("button", name="确认合并", exact=True).click()
        confirm = self.page.get_by_role("dialog").last
        expect(confirm.get_by_role("heading", name="确认合并组织")).to_be_visible()
        confirm.get_by_role("button", name="确认合并", exact=True).click()
        expect(confirm).to_be_hidden()

    def merge_org(self, source: str, target: str) -> None:
        """将源组织合并到目标组织（完整流程）。"""
        self.open_merge_dialog(source)
        self.select_merge_target(target)
        self.confirm_merge()

    # ---------- 组织层级规则 ----------

    def expect_child_org_allowed(self, name: str, allowed: bool) -> None:
        """断言组织概览页「新建子组织」按钮是否可用。

        5 级组织按钮 disabled，title 为「组织层级已达上限（5层）…」。
        """
        self.open_org_overview(name)
        btn = self.page.get_by_role("button", name="新建子组织")
        if allowed:
            expect(btn).to_be_enabled()
        else:
            expect(btn).to_be_disabled()
            expect(btn).to_have_attribute("title", re.compile(r"5\s*层"))
