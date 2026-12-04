"""智能体空间独立用例：每个功能一条，互不依赖。"""

import pytest

from pages.asdm.workspace.workspace_detail_page import WorkspaceDetailPage
from pages.asdm.workspace.workspaces_page import WorkspacesPage

RESOURCE_TYPES = ["MCP", "技能", "规约", "知识空间", "场景智能体"]


@pytest.mark.mutation
def test_create_workspace(workspaces_page: WorkspacesPage, workspace: str) -> None:
    workspaces_page.expect_workspace_visible(workspace)


@pytest.mark.mutation
@pytest.mark.parametrize("resource_type", RESOURCE_TYPES)
def test_link_resource(
    workspaces_page: WorkspacesPage,
    detail_page: WorkspaceDetailPage,
    workspace: str,
    resource_type: str,
) -> None:
    detail_page.open_workspace(workspace)
    detail_page.click_resource_tab()
    # 资源名称由页面对象从弹窗"可选资源"中动态获取，不在用例里写死
    detail_page.link_resource(resource_type)


@pytest.mark.mutation
def test_edit_workspace(workspaces_page: WorkspacesPage, editable_workspace) -> None:
    old_name = editable_workspace.name
    new_name = f"{old_name}-edited"
    description = "E2E 编辑后的描述"
    manual = "## E2E 编辑后的使用手册"

    workspaces_page.edit_workspace(old_name, new_name, description, manual)
    editable_workspace.name = new_name  # 让 teardown 按改名后的名称清理
    workspaces_page.expect_workspace_visible(new_name)
    workspaces_page.expect_workspace_fields(new_name, description, manual)


@pytest.mark.mutation
def test_run_workspace(
    detail_page: WorkspaceDetailPage, workspace: str
) -> None:
    detail_page.open_workspace(workspace)
    detail_page.click_run_tab()
    status = detail_page.trigger_run_and_wait("运行智能体空间")
    assert "成功" in status, f"智能体空间运行结果为【{status}】，预期【成功】"


@pytest.mark.query
def test_search_workspace(workspaces_page: WorkspacesPage, workspace: str) -> None:
    workspaces_page.search(workspace)
    workspaces_page.expect_workspace_visible(workspace)


@pytest.mark.query
def test_clear_search(workspaces_page: WorkspacesPage, workspace: str) -> None:
    workspaces_page.search(workspace)
    workspaces_page.clear_search()
    workspaces_page.expect_search_cleared()


@pytest.mark.mutation
def test_delete_workspace(workspaces_page: WorkspacesPage, workspace: str) -> None:
    workspaces_page.delete_workspace(workspace)
    workspaces_page.expect_workspace_not_visible(workspace)
