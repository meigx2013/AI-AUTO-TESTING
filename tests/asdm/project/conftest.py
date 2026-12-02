"""组织项目专属 fixture：页面对象 + 测试数据（仅对 project/ 目录生效）。"""

import uuid

import pytest
from playwright.sync_api import Page

from config.read_config import ORG_NAME
from pages.asdm.project.projects_page import ProjectsPage

# 平台在窄屏会把左侧栏收进抽屉，导致「组织单元设置」入口不可见；
# 统一使用与录制一致的桌面视口，保证侧栏常驻。
DESKTOP_VIEWPORT = {"width": 1440, "height": 900}


@pytest.fixture
def projects_page(logged_in_page: Page, base_url: str) -> ProjectsPage:
    """页面对象：进入目标组织的概览页（未配置组织名时取导航里第一个组织）。"""
    logged_in_page.set_viewport_size(DESKTOP_VIEWPORT)
    page = ProjectsPage(logged_in_page, base_url)
    page.open_console()
    page.open_organization(ORG_NAME)
    return page


@pytest.fixture
def project(projects_page: ProjectsPage):
    """每条用例独立创建一个临时项目，用例结束后删除（用例内已删除则跳过）。"""
    name = f"E2E项目-{uuid.uuid4().hex[:6]}"
    identifier = f"proj-e2e-{uuid.uuid4().hex[:6]}"
    projects_page.create_project(name, identifier)
    yield name
    # teardown：按名称搜索定位该行（不受分页影响），存在则删除
    projects_page.open_project_settings(name)
    if projects_page.project_row(name).count():
        projects_page.delete_project(name)
