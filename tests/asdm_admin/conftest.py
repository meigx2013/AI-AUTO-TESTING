"""超级管理员专属 fixture：超管页面对象。

登录态复用公共 conftest 的 logged_in_page，
但 storage_state 按 ENV=sit-admin 隔离，与普通 sit 账号互不污染。
"""

import pytest
from playwright.sync_api import Page

from config.read_config import BASE_URL
from pages.asdm_admin.admin_page import AdminPage
from pages.asdm_admin.org_overview_page import OrgOverviewPage
from pages.asdm_admin.platform_settings_page import PlatformSettingsPage


@pytest.fixture
def admin_page(logged_in_page: Page) -> AdminPage:
    """超管门户页面对象：复用登录态，打开 /portal/ 首页。"""
    page = AdminPage(logged_in_page, BASE_URL)
    page.open()
    return page


@pytest.fixture
def platform_settings_page(logged_in_page: Page) -> PlatformSettingsPage:
    """平台级设置页对象：复用登录态，直接打开 /server/_settings。"""
    page = PlatformSettingsPage(logged_in_page, BASE_URL)
    page.open()
    page.expect_loaded()
    return page


@pytest.fixture
def org_overview_page(logged_in_page: Page) -> OrgOverviewPage:
    """组织概览页对象：复用登录态，具体组织由用例导航进入。"""
    return OrgOverviewPage(logged_in_page, BASE_URL)
