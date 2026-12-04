"""场景智能体用例：query 查询类 + mutation 生命周期类。"""

import re

import pytest
from playwright.sync_api import expect

from pages.asdm.library.toolsets.toolsets_page import ToolsetsPage


# ============================================================
# mutation：完整生命周期（发布 → 编辑 → 下载 → 复制 → 删除）
# 每条依赖 published_toolset，fixture 会先清理同名再独立发布，
# teardown 兜底删除，保证下次可重复上传。
# ============================================================

@pytest.mark.mutation
def test_publish_toolset(
    toolsets_page: ToolsetsPage, published_toolset: None
) -> None:
    """发布：fixture 已完成上传，断言资源出现在列表。"""
    toolsets_page.expect_toolset_visible(ToolsetsPage.TOOLSET_REGISTRY_ID)


@pytest.mark.mutation
def test_edit_toolset(
    toolsets_page: ToolsetsPage, published_toolset: None
) -> None:
    """编辑：修改描述，断言保存后的值为新描述。"""
    registry_id = ToolsetsPage.TOOLSET_REGISTRY_ID
    new_description = "E2E 编辑后的场景智能体描述"

    toolsets_page.edit_toolset(registry_id, new_description)
    toolsets_page.expect_toolset_edit_values(
        registry_id, ToolsetsPage.TOOLSET_NAME, new_description
    )


@pytest.mark.mutation
def test_download_toolset(
    toolsets_page: ToolsetsPage, published_toolset: None
) -> None:
    """下载：断言下载文件名格式为 {registry_id}-{version}.zip。"""
    registry_id = ToolsetsPage.TOOLSET_REGISTRY_ID

    filename = toolsets_page.download_toolset(registry_id, ToolsetsPage.TOOLSET_VERSION)
    assert filename == f"{registry_id}-{ToolsetsPage.TOOLSET_VERSION}.zip"


@pytest.mark.mutation
def test_copy_install_command(
    toolsets_page: ToolsetsPage, published_toolset: None
) -> None:
    """复制安装命令：断言提示出现且剪贴板内容包含 CLI 安装命令。"""
    registry_id = ToolsetsPage.TOOLSET_REGISTRY_ID

    command = toolsets_page.copy_install_command(registry_id)
    assert f"asdm toolset install {registry_id}" in command


@pytest.mark.mutation
def test_delete_toolset(
    toolsets_page: ToolsetsPage, published_toolset: None
) -> None:
    """删除：断言删除成功后资源从列表消失。"""
    registry_id = ToolsetsPage.TOOLSET_REGISTRY_ID

    toolsets_page.delete_toolset(registry_id)
    toolsets_page.expect_toolset_absent(registry_id)


# ============================================================
# query：只读查询（生产环境可安全执行）
# ============================================================

@pytest.mark.query
def test_open_toolsets_page(toolsets_page: ToolsetsPage) -> None:
    """打开页面：断言标题「场景智能体」可见。"""
    expect(toolsets_page.page.get_by_role("heading", name="场景智能体", exact=True)).to_be_visible()


@pytest.mark.query
def test_search_toolset_by_name(toolsets_page: ToolsetsPage) -> None:
    """搜索：动态取第一个资源名搜索，断言结果非空。"""
    _, name = toolsets_page.first_toolset()
    toolsets_page.search(name)
    toolsets_page.expect_search_active()


@pytest.mark.query
def test_search_toolset_no_result(toolsets_page: ToolsetsPage) -> None:
    """搜索无结果：断言空态文案。"""
    toolsets_page.search("not-exist-xyz")
    toolsets_page.expect_no_result()


@pytest.mark.query
def test_clear_search(toolsets_page: ToolsetsPage) -> None:
    """清除搜索：搜索后点击清除，断言清除按钮消失。"""
    toolsets_page.search("not-exist-xyz")
    toolsets_page.clear_search()
    expect(toolsets_page.page.get_by_role("button", name="清除", exact=True)).to_have_count(0)


@pytest.mark.query
def test_filter_by_category(toolsets_page: ToolsetsPage) -> None:
    """分类筛选：筛选「研发主流程」0 项，切回「全部」恢复。"""
    toolsets_page.filter_category("研发主流程")
    expect(toolsets_page.page.get_by_text(re.compile(r"第 1-0 项，共 0 项"))).to_be_visible()

    toolsets_page.filter_category("全部")
    expect(toolsets_page.page.locator("[data-resource-id]").first).to_be_visible()


@pytest.mark.query
def test_sort_by_name(toolsets_page: ToolsetsPage) -> None:
    """排序：切换「名称」，断言排序按钮文案变化。"""
    toolsets_page.sort_by("名称")
    toolsets_page.expect_sort_option("名称")


@pytest.mark.query
def test_switch_list_and_grid_view(toolsets_page: ToolsetsPage) -> None:
    """视图切换：列表视图 URL 含 view=list，切回网格后 URL 恢复。"""
    toolsets_page.switch_to_list_view()
    expect(toolsets_page.page).to_have_url(re.compile(r"view=list"))

    toolsets_page.switch_to_grid_view()
    expect(toolsets_page.page).not_to_have_url(re.compile(r"view=list"))


@pytest.mark.query
def test_open_toolset_detail(toolsets_page: ToolsetsPage) -> None:
    """打开详情：点击第一个卡片，断言详情页标题出现。"""
    registry_id, name = toolsets_page.first_toolset()
    toolsets_page.open_detail(registry_id)
    expect(toolsets_page.page.get_by_role("heading", name=name, exact=True)).to_be_visible()
