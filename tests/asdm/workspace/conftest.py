"""智能体空间专属 fixture：页面对象 + 测试数据（仅对 workspace/ 目录生效）。"""

import uuid
from dataclasses import dataclass

import pytest
from playwright.sync_api import Page

from pages.asdm.workspace.workspace_detail_page import WorkspaceDetailPage
from pages.asdm.workspace.workspaces_page import WorkspacesPage


@pytest.fixture
def workspaces_page(logged_in_page: Page, base_url: str) -> WorkspacesPage:
    """列表页对象：依赖通用登录态，创建后自动打开列表页。"""
    ws = WorkspacesPage(logged_in_page, base_url)
    ws.open()
    return ws


@pytest.fixture
def detail_page(logged_in_page: Page, base_url: str) -> WorkspaceDetailPage:
    """详情页对象：依赖通用登录态，不自动导航。"""
    return WorkspaceDetailPage(logged_in_page, base_url)


@dataclass
class WorkspaceRef:
    """可变空间引用：用例修改名称后，teardown 按改名后的值清理。"""

    name: str


@pytest.fixture
def workspace(workspaces_page: WorkspacesPage) -> str:
    """每条用例独立创建一个临时空间，用例结束后删除。"""
    name = f"E2E智能体空间-{uuid.uuid4().hex[:6]}"
    workspaces_page.create_workspace(name, "E2E 自动化")
    workspaces_page.open()
    yield name
    # teardown：先搜索定位该空间（不受分页影响），再删除
    workspaces_page.open()
    workspaces_page.search(name)
    if workspaces_page.workspace_item(name).count():
        workspaces_page.delete_workspace(name)


@pytest.fixture
def editable_workspace(workspaces_page: WorkspacesPage) -> WorkspaceRef:
    """供编辑用例使用：名称可被用例修改，teardown 按改名后的名称清理。"""
    name = f"E2E智能体空间-{uuid.uuid4().hex[:6]}"
    workspaces_page.create_workspace(name, "E2E 自动化")
    workspaces_page.open()
    ref = WorkspaceRef(name)
    yield ref
    workspaces_page.open()
    workspaces_page.search(ref.name)
    if workspaces_page.workspace_item(ref.name).count():
        workspaces_page.delete_workspace(ref.name)