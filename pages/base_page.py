"""所有 Page Object 的基类：公共导航与等待能力。"""

import re

from playwright.sync_api import Page, expect


class BasePage:
    path: str = ""

    def __init__(self, page: Page, base_url: str) -> None:
        self.page = page
        self.base_url = base_url.rstrip("/") + "/"

    def open(self) -> None:
        url = self.base_url if not self.path else f"{self.base_url.rstrip('/')}/{self.path.lstrip('/')}"
        self.page.goto(url)

    def expect_url_contains(self, text: str) -> None:
        expect(self.page).to_have_url(re.compile(re.escape(text)))
