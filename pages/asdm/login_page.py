"""ASDM 登录页面对象。"""

from urllib.parse import urlsplit

from playwright.sync_api import Locator, Page, TimeoutError as PlaywrightTimeoutError, expect

from pages.base_page import BasePage


class LoginPage(BasePage):
    path = "signin"

    # 登录页偶发加载慢：不等所有资源 load，DOM 就绪即继续；超时放宽并重试一次
    NAV_TIMEOUT_MS = 60_000  # 单次 goto 最大等待毫秒数，覆盖 config.ini 的 30s 默认超时
    FORM_WAIT_MS = 15_000    # goto 后等登录输入框可见的毫秒数，确保表单已渲染可填
    NAV_ATTEMPTS = 2         # 导航超时重试次数，应对偶发网络抖动（含首次共 2 次）

    def open(self) -> None:
        """登录页在站点根路径（/signin），不在项目路径下。"""
        parts = urlsplit(self.base_url)
        url = f"{parts.scheme}://{parts.netloc}/signin"
        for attempt in range(1, self.NAV_ATTEMPTS + 1):
            try:
                self.page.goto(url, wait_until="domcontentloaded", timeout=self.NAV_TIMEOUT_MS)
                expect(self.email_input).to_be_visible(timeout=self.FORM_WAIT_MS)
                return
            except PlaywrightTimeoutError:
                if attempt == self.NAV_ATTEMPTS:
                    raise

    @property
    def email_input(self) -> Locator:
        return self.page.get_by_placeholder("请输入邮箱地址")

    @property
    def password_input(self) -> Locator:
        return self.page.get_by_placeholder("请输入您的密码")

    @property
    def login_button(self) -> Locator:
        return self.page.get_by_role("button", name="登录", exact=True)

    def login(self, email: str, password: str) -> None:
        self.email_input.fill(email)
        self.password_input.fill(password)
        self.login_button.click()

    def expect_login_page(self) -> None:
        expect(self.page.get_by_role("heading", name="登录 ASDM")).to_be_visible()
