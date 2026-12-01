"""智能体空间详情页：资源关联 + 运行。"""

import re
import time

import allure
from playwright.sync_api import Locator, Page, Response, expect

from pages.base_page import BasePage


class WorkspaceDetailPage(BasePage):
    """URL 形如 /proj-waj-1/_workspaces/workspaces/{id}。"""

    # 轮询运行结果的间隔（毫秒）
    RUN_POLL_INTERVAL_MS = 2000
    # 等待弹窗"可选资源"异步加载的最长秒数；超时后明确报错，避免 click 卡满 30s
    RESOURCE_LOAD_WAIT_S = 10

    def open_workspace(self, name: str) -> None:
        self.page.get_by_role("heading", name=name, exact=True).click()
        self.page.wait_for_url("**/_workspaces/workspaces/*")

    def click_resource_tab(self) -> None:
        self.page.get_by_role("button", name="资源", exact=True).click()

    def _open_resource_dialog(self, resource_type: str) -> Locator:
        """选中资源类型并打开「管理XX」弹窗。"""
        self.page.get_by_role("button", name=re.compile(rf"{resource_type}\s+\d+\s*项")).click()
        self.page.get_by_role("button", name=re.compile(rf"管理\s*{resource_type}")).click()
        dialog = self.page.get_by_role("dialog", name=resource_type)
        expect(dialog).to_be_visible()
        return dialog

    @staticmethod
    def _resource_panel(dialog: Locator, title: str) -> Locator:
        """按标题定位弹窗内的「可选资源 / 已关联」面板。"""
        return dialog.get_by_role("heading", name=title).locator("xpath=../..")

    def _selectable_resources(self, dialog: Locator) -> list[tuple[str, Locator]]:
        """读取「可选资源」中的 (资源名, 按钮)，资源名取按钮首行，不依赖写死数据。"""
        buttons = self._resource_panel(dialog, "可选资源").get_by_role("button")
        deadline = time.monotonic() + self.RESOURCE_LOAD_WAIT_S
        while time.monotonic() < deadline and not buttons.count():
            self.page.wait_for_timeout(200)

        resources: list[tuple[str, Locator]] = []
        for i in range(buttons.count()):
            button = buttons.nth(i)
            text = button.inner_text().strip()
            name = text.splitlines()[0].strip() if text else ""
            if name:
                resources.append((name, button))
        return resources

    def link_resource(self, resource_type: str) -> str:
        """从弹窗「可选资源」动态取一个资源关联，返回实际关联的资源名。

        没有任何可选资源时立即报出可读错误（便于提前准备资源），
        而不是等 30s 的 click 超时。
        """
        dialog = self._open_resource_dialog(resource_type)
        resources = self._selectable_resources(dialog)
        if not resources:
            allure.attach(
                f"资源类型【{resource_type}】弹窗内容：\n{dialog.inner_text()}",
                name=f"no-selectable-{resource_type}",
                attachment_type=allure.attachment_type.TEXT,
            )
            raise AssertionError(
                f"资源类型【{resource_type}】没有可选资源，请先在资源库准备资源后重试。"
            )

        allure.attach(
            f"资源类型【{resource_type}】可选资源：\n"
            + "\n".join(name for name, _ in resources),
            name=f"selectable-{resource_type}",
            attachment_type=allure.attachment_type.TEXT,
        )
        resource_name, button = resources[0]
        button.click()
        # 断言资源真的出现在"已关联"区块内（而非仅仅标题可见）
        linked_section = self._resource_panel(dialog, "已关联")
        expect(linked_section.get_by_text(resource_name, exact=True)).to_be_visible()
        dialog.get_by_role("button", name="Close", exact=True).click()
        return resource_name

    def click_run_tab(self) -> None:
        self.page.get_by_role("button", name="运行", exact=True).click()

    def trigger_run(self, prompt: str) -> None:
        """触发运行（不等待结果，供不需要断言结果的场景使用）。"""
        self.page.get_by_role("button", name="触发运行").nth(1).click()
        dialog = self.page.get_by_role("dialog")
        dialog.get_by_role("textbox", name="提示文本 *").fill(prompt)
        dialog.get_by_role("button", name="触发运行").click()

    def trigger_run_and_wait(self, prompt: str, timeout_ms: int = 180000) -> str:
        """触发运行并轮询等待终态，返回运行 tab 页的最终状态文本（成功/失败）。

        - 用例通过 workspace fixture 使用"新建的临时空间"，运行历史为空，
          因此运行 tab 出现的 成功/失败 字样必然来自本次触发；
        - 过程中监听所有 5xx 接口响应（如点击运行瞬间偶发的 500），
          结束后附加到 Allure 报告，便于即使没截到图也能定位问题。
        """
        server_errors: list[str] = []

        def _on_response(resp: Response) -> None:
            if resp.status >= 500:
                server_errors.append(f"{resp.status} {resp.url}")

        self.page.on("response", _on_response)
        try:
            self.trigger_run(prompt)
            expect(self.page.get_by_role("dialog")).to_be_hidden()
            status = self._wait_run_finished(timeout_ms)
        finally:
            self.page.remove_listener("response", _on_response)
            if server_errors:
                allure.attach(
                    "\n".join(server_errors),
                    name="run-5xx-api-responses",
                    attachment_type=allure.attachment_type.TEXT,
                )
        return status

    def _wait_run_finished(self, timeout_ms: int) -> str:
        """轮询运行 tab，等待出现终态字样（成功/失败），返回命中的文本。"""
        deadline = time.monotonic() + timeout_ms / 1000
        status_loc = self.page.get_by_text(re.compile(r"成功|失败"))
        while time.monotonic() < deadline:
            if status_loc.count():
                return status_loc.first.inner_text().strip()
            self.page.wait_for_timeout(self.RUN_POLL_INTERVAL_MS)
        raise TimeoutError(
            f"等待运行结果超时（{timeout_ms}ms）：运行 tab 未出现 成功/失败 字样"
        )

    def click_back(self) -> None:
        self.page.get_by_role("button", name="返回").click()
