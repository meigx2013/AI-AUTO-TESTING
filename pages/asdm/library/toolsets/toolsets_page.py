"""场景智能体（toolsets）列表页：查询、发布、编辑、下载、复制、删除。"""

import re
from pathlib import Path

from playwright.sync_api import Locator, Page, expect

from pages.base_page import BasePage


class ToolsetsPage(BasePage):
    path = "_library/toolsets"

    # 测试资源固定标识
    TOOLSET_NAME = "场景智能体-test"
    TOOLSET_REGISTRY_ID = "e2e-toolset-test"
    TOOLSET_VERSION = "1.0.0"

    # 弹窗标题（这些弹窗没有 role=dialog，是 fixed inset-0 遮罩层，只能按标题文本过滤）
    UPLOAD_MODAL_TITLE = "上传场景智能体"
    EDIT_MODAL_TITLE = "编辑场景智能体"
    DELETE_MODAL_TITLE = "确认删除"
    CONFIRM_MODAL_TITLE = "上传确认"

    @property
    def publish_button(self) -> Locator:
        return self.page.get_by_role("button", name="发布新场景智能体")

    def _modal(self, title: str) -> Locator:
        """定位无 role=dialog 的遮罩弹窗：按标题文本过滤 fixed 遮罩层。"""
        return self.page.locator('[class*="fixed"][class*="inset-0"]').filter(has_text=title)

    def toolset_card(self, registry_id: str) -> Locator:
        """按 data-resource-id（即 registry_id）定位资源卡片，不随名称变化。"""
        return self.page.locator(f"[data-resource-id='{registry_id}']")

    # ---------- 查询 ----------

    def search(self, keyword: str) -> None:
        self.page.get_by_role("button", name="搜索", exact=True).click()
        box = self.page.get_by_placeholder("按名称或描述搜索...")
        box.fill(keyword)
        box.press("Enter")

    def clear_search(self) -> None:
        self.page.get_by_role("button", name="清除", exact=True).click()

    def filter_category(self, category: str) -> None:
        """按分类筛选；「筛选」是 toggle，需先确保面板打开再点分类。"""
        filter_btn = self.page.get_by_role("button", name="筛选", exact=True)
        target = self.page.get_by_role("button", name=re.compile(category))
        if not target.is_visible():
            filter_btn.click()
            target.wait_for(state="visible")
        target.click()

    def sort_by(self, option: str) -> None:
        """切换排序：最近添加 / 最近更新 / 名称。"""
        self.page.get_by_role("button", name=re.compile("^排序：")).click()
        self.page.get_by_role("button", name=option, exact=True).click()

    def switch_to_list_view(self) -> None:
        self.page.get_by_role("button", name="列表视图").click()
        self.page.wait_for_url("**/toolsets?view=list")

    def switch_to_grid_view(self) -> None:
        self.page.get_by_title("Grid view").click()
        self.page.wait_for_url("**/toolsets")

    def first_toolset(self) -> tuple[str, str]:
        """动态读取第一个资源的 (registry_id, 名称)，不写死业务数据。"""
        card = self.page.locator("[data-resource-id]").first
        registry_id = card.get_attribute("data-resource-id") or ""
        name = card.locator("[title]").first.get_attribute("title") or registry_id
        return registry_id, name

    def open_detail(self, registry_id: str) -> None:
        """点击卡片进入详情页。"""
        self.toolset_card(registry_id).click()
        self.page.wait_for_url("**/_library/toolsets/*")

    # ---------- 发布 ----------

    def publish_toolset(self, zip_path: Path, category: str = "自定义") -> None:
        """上传 zip 发布场景智能体，并等待发布成功。"""
        self.publish_button.click()
        upload = self._modal(self.UPLOAD_MODAL_TITLE)
        upload.locator('input[type="file"]').set_input_files(str(zip_path))

        # 文件解析是异步的：若 zip 结构被判成其他类型，会弹「上传确认」
        self.page.wait_for_timeout(1000)
        confirm = self._modal(self.CONFIRM_MODAL_TITLE)
        if confirm.count():
            confirm.get_by_role("button", name="是").click()
            self.page.wait_for_timeout(500)

        # 资源信息表单展开后，选择分类并提交
        expect(upload.get_by_placeholder("请输入资源名称")).to_be_visible()
        upload.locator("select").select_option(category)
        upload.get_by_role("button", name="上传", exact=True).click()

        expect(
            self.page.get_by_text(f"场景智能体《{self.TOOLSET_NAME}》发布成功")
        ).to_be_visible()
        expect(self.toolset_card(self.TOOLSET_REGISTRY_ID)).to_be_visible()

    # ---------- 编辑 ----------

    def edit_toolset(self, registry_id: str, description: str) -> None:
        """编辑描述（名称保持不变，避免清理时按名称搜不到）。"""
        card = self.toolset_card(registry_id)
        card.get_by_role("button", name="编辑").click()
        modal = self._modal(self.EDIT_MODAL_TITLE)
        modal.get_by_placeholder("请输入资源描述").fill(description)
        modal.get_by_role("button", name="保存", exact=True).click()
        expect(modal).to_be_hidden()

    def expect_toolset_edit_values(self, registry_id: str, name: str, description: str) -> None:
        """重新打开编辑弹窗，断言名称、描述为保存后的值。"""
        card = self.toolset_card(registry_id)
        card.get_by_role("button", name="编辑").click()
        modal = self._modal(self.EDIT_MODAL_TITLE)
        expect(modal.get_by_placeholder("请输入资源名称")).to_have_value(name)
        expect(modal.get_by_placeholder("请输入资源描述")).to_have_value(description)
        modal.get_by_role("button", name="取消", exact=True).click()
        expect(modal).to_be_hidden()

    # ---------- 下载 ----------

    def download_toolset(self, registry_id: str, version: str) -> str:
        """点击下载并返回建议文件名，格式为 {registry_id}-{version}.zip。"""
        card = self.toolset_card(registry_id)
        with self.page.expect_download() as download_info:
            card.get_by_role("button", name="下载").click()
        return download_info.value.suggested_filename

    # ---------- 复制 ----------

    def copy_install_command(self, registry_id: str) -> str:
        """点击复制安装命令，轮询剪贴板直至拿到安装命令并返回。"""
        card = self.toolset_card(registry_id)
        card.get_by_role("button", name="复制安装命令").click()
        # toast「已复制！」生命周期极短（约1秒），改用轮询剪贴板作为核心断言
        for _ in range(10):
            try:
                text = self.page.evaluate("() => navigator.clipboard.readText()")
                if text:
                    return text
            except Exception:
                pass
            self.page.wait_for_timeout(300)
        return ""

    # ---------- 删除 ----------

    def _confirm_delete(self, card: Locator) -> None:
        card.get_by_role("button", name="删除").click()
        modal = self._modal(self.DELETE_MODAL_TITLE)
        modal.get_by_role("button", name="确认删除", exact=True).click()
        expect(card).to_have_count(0)

    def delete_toolset(self, registry_id: str) -> None:
        card = self.toolset_card(registry_id)
        self._confirm_delete(card)
        expect(self.page.get_by_text("删除成功")).to_be_visible()

    def ensure_toolset_absent(self) -> None:
        """pre-clean / teardown 兜底：搜索并删除同名资源，保证下次可重复上传。"""
        self.open()
        self.search(self.TOOLSET_NAME)
        card = self.toolset_card(self.TOOLSET_REGISTRY_ID)
        if card.count():
            self._confirm_delete(card)
        self.clear_search()

    # ---------- 断言 ----------

    def expect_toolset_visible(self, registry_id: str) -> None:
        expect(self.toolset_card(registry_id)).to_be_visible()

    def expect_toolset_absent(self, registry_id: str) -> None:
        expect(self.toolset_card(registry_id)).to_have_count(0)

    def expect_search_active(self) -> None:
        """断言搜索已生效：清除按钮出现且结果非空。"""
        expect(self.page.get_by_role("button", name="清除", exact=True)).to_be_visible()
        expect(self.page.locator("[data-resource-id]").first).to_be_visible()

    def expect_no_result(self) -> None:
        """断言搜索/筛选空态。"""
        expect(self.page.get_by_text("未找到场景智能体")).to_be_visible()

    def expect_sort_option(self, option: str) -> None:
        expect(self.page.get_by_role("button", name=f"排序：{option}")).to_be_visible()
