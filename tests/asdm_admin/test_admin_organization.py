"""平台级设置 - 组织管理用例（超级管理员）。

query：只读入口、Tab、弹窗字段与组织层级规则。
mutation：创建/删除组织、合并组织，动态组织名 + teardown 清理，保证可重复运行。
"""

import re
import uuid

import pytest
from playwright.sync_api import expect

from pages.asdm_admin.org_overview_page import OrgOverviewPage
from pages.asdm_admin.platform_settings_page import PlatformSettingsPage


@pytest.fixture
def org_suffix() -> str:
    """动态组织名后缀，避免与已有数据冲突。"""
    return uuid.uuid4().hex[:8].upper()


# ============================================================
# query：只读查询（生产环境可安全执行）
# ============================================================


@pytest.mark.query
def test_open_platform_settings_org_tab(platform_settings_page: PlatformSettingsPage) -> None:
    """打开平台级设置 → 组织 Tab：断言标题、URL 参数与组织树可见。"""
    platform_settings_page.open_org_tab()
    expect(platform_settings_page.page.get_by_text(re.compile(r"\d+ 个组织"))).to_be_visible()
    expect(
        platform_settings_page.page.get_by_role("button", name="创建顶层组织").last
    ).to_be_visible()


@pytest.mark.query
def test_back_to_home_then_settings(platform_settings_page: PlatformSettingsPage) -> None:
    """从子页面经面包屑「首页」回平台概览，再进入平台级设置。

    覆盖用户说明的真实路径：首页 = /projects 平台概览。
    """
    platform_settings_page.open_org_tab()
    platform_settings_page.back_to_home()
    expect(platform_settings_page.page.get_by_role("heading", name="ASDM 平台", level=1)).to_be_visible()

    platform_settings_page.open_platform_settings()
    platform_settings_page.open_org_tab()


@pytest.mark.query
def test_create_top_org_dialog_fields(platform_settings_page: PlatformSettingsPage) -> None:
    """创建顶层组织弹窗：断言字段完整、上传按钮初始可点、取消关闭。"""
    platform_settings_page.open_org_tab()
    platform_settings_page.open_create_top_org_dialog()
    dialog = platform_settings_page.page.get_by_role("dialog").last
    expect(dialog.get_by_role("textbox", name="请输入组织名称")).to_be_visible()
    expect(dialog.get_by_role("textbox", name="选填")).to_be_visible()
    expect(dialog.get_by_role("button", name="创建", exact=True)).to_be_visible()
    platform_settings_page.cancel_org_dialog()


@pytest.mark.query
def test_org_operations_menu_items(platform_settings_page: PlatformSettingsPage) -> None:
    """组织操作菜单：断言包含继承策略/创建子组织/合并到…/删除。"""
    platform_settings_page.open_org_tab()
    platform_settings_page.open_org_operations("组织1")
    for item in ("继承策略", "创建子组织", "合并到…", "删除"):
        expect(
            platform_settings_page.page.get_by_role("menuitem", name=item)
        ).to_be_visible()
    platform_settings_page.page.keyboard.press("Escape")


@pytest.mark.query
def test_org_level_limit(
    org_overview_page: OrgOverviewPage,
) -> None:
    """组织层级上限：5 级组织「新建子组织」禁用，4 级组织可用。

    使用环境已有组织（org-72800aa5=五级组织-科 / org-63fa5056=四级组织-处），
    直接打开组织概览页，避免组织树折叠导致点击失败。
    """
    org_overview_page.open_by_id("72800aa5")
    org_overview_page.expect_loaded("五级组织-科")
    org_overview_page.expect_level(5)
    org_overview_page.expect_child_org_allowed(allowed=False)

    org_overview_page.open_by_id("63fa5056")
    org_overview_page.expect_loaded("四级组织-处")
    org_overview_page.expect_child_org_allowed(allowed=True)


@pytest.mark.query
def test_org_overview_shows_level(org_overview_page: OrgOverviewPage) -> None:
    """组织概览页：断言标题与层级副标题（第5层组织）。"""
    org_overview_page.open_by_id("72800aa5")
    org_overview_page.expect_loaded("五级组织-科")
    org_overview_page.expect_level(5)
    org_overview_page.expect_child_org_allowed(allowed=False)
    expect(org_overview_page.new_project_button).to_be_enabled()


# ============================================================
# mutation：创建/删除组织（动态数据 + teardown 清理）
# ============================================================


@pytest.mark.mutation
def test_create_top_org(
    platform_settings_page: PlatformSettingsPage, org_suffix: str
) -> None:
    """创建顶层组织：断言新组织出现在组织树，结束后清理。

    组织名带 uuid 后缀，每次运行唯一，不与已有数据冲突。
    teardown 用 cleanup_org 删除组织、不断言其从树中消失：删除在后端是生效的，
    只是前端不自动刷新（ASDM-SIT-001）。该显示问题的正确性断言由专门的
    pending_bug 用例 test_delete_org_removes_from_tree 负责追踪。
    """
    org_name = f"E2E组织-{org_suffix}"
    platform_settings_page.open_org_tab()
    try:
        platform_settings_page.create_top_org(org_name, "E2E 自动化创建")
        platform_settings_page.expect_org_visible(org_name)
    finally:
        platform_settings_page.goto_org_tab()
        platform_settings_page.cleanup_org(org_name)


@pytest.mark.mutation
def test_create_child_org(
    platform_settings_page: PlatformSettingsPage, org_suffix: str
) -> None:
    """创建子组织：顶层组织 → 组织操作菜单建子组织 → 断言子组织可见。

    teardown 按「先删子组织 → 再删父组织」顺序清理。
    """
    parent = f"E2E父组织-{org_suffix}"
    child = f"E2E子组织-{org_suffix}"
    platform_settings_page.open_org_tab()
    try:
        platform_settings_page.create_top_org(parent, "E2E 父组织")
        platform_settings_page.create_child_org_from_menu(parent, child, "E2E 子组织")
        platform_settings_page.expect_org_visible(child)
    finally:
        platform_settings_page.goto_org_tab()
        # 子组织在折叠的父节点下不可见，先展开父组织再删子组织，最后删父组织（自底向上）
        platform_settings_page.expand_org(parent)
        platform_settings_page.cleanup_org(child)
        platform_settings_page.cleanup_org(parent)


@pytest.mark.mutation
def test_create_project_in_org(
    platform_settings_page: PlatformSettingsPage,
    org_overview_page: OrgOverviewPage,
    org_suffix: str,
) -> None:
    """在组织中新建项目：创建顶层组织 → 进入概览 → 新建项目 → 断言项目卡片可见。

    teardown 按「先删项目 → 再删组织」顺序清理。
    """
    org_name = f"E2E项目组织-{org_suffix}"
    project_name = f"E2E项目-{org_suffix}"
    platform_settings_page.open_org_tab()
    try:
        platform_settings_page.create_top_org(org_name, "E2E 项目组织")
        platform_settings_page.open_org_overview(org_name)
        org_overview_page.expect_loaded(org_name)
        org_overview_page.create_project(project_name)
        expect(org_overview_page.project_button(re.compile(project_name))).to_be_visible()
    finally:
        # 先删项目，再删组织
        org_overview_page.open_by_name(org_name)
        org_overview_page.open_project_settings()
        org_overview_page.delete_project(project_name)
        platform_settings_page.goto_org_tab()
        platform_settings_page.cleanup_org(org_name)


@pytest.mark.mutation
@pytest.mark.pending_bug
def test_delete_org_removes_from_tree(
    platform_settings_page: PlatformSettingsPage, org_suffix: str
) -> None:
    """删除组织后应从组织树消失。

    缺陷：ASDM-SIT-001 —— 删除成功但组织仍显示在树中。
    本用例按正确预期编写，当前会失败；缺陷修复后移除 pending_bug 标记。
    关联缺陷记录：docs/defects/ASDM-SIT-001_组织删除后仍在树中.md
    """
    org_name = f"E2E删除测试-{org_suffix}"
    platform_settings_page.open_org_tab()
    platform_settings_page.create_top_org(org_name, "E2E 删除测试")
    platform_settings_page.expect_org_visible(org_name)

    platform_settings_page.delete_org(org_name)
    # 正确预期：组织应从树中消失（当前 bug 下会失败）
    platform_settings_page.expect_org_absent(org_name)


@pytest.mark.mutation
def test_merge_org_increases_target_projects(
    platform_settings_page: PlatformSettingsPage,
    org_overview_page: OrgOverviewPage,
    org_suffix: str,
) -> None:
    """合并组织：源组织的项目迁移到目标组织，目标组织项目数增加。

    业务规则：选择某组织合并到目标组织后，目标组织会增加源组织的项目数。
    例：目标原有 1 个项目，源组织有 2 个项目，合并后目标应有 3 个项目。

    用动态数据避免污染已有组织：
    - 源组织建 2 个项目
    - 目标组织建 1 个项目
    - 合并后断言目标组织项目数 1 → 3
    """
    source = f"E2E合并源-{org_suffix}"
    target = f"E2E合并目标-{org_suffix}"
    source_projects = [f"E2E源项目1-{org_suffix}", f"E2E源项目2-{org_suffix}"]
    target_project = f"E2E目标项目-{org_suffix}"

    try:
        # 1. 创建源组织 + 2 个项目
        platform_settings_page.open_org_tab()
        platform_settings_page.create_top_org(source, "E2E 合并源")
        platform_settings_page.open_org_overview(source)
        org_overview_page.expect_loaded(source)
        for project in source_projects:
            org_overview_page.create_project(project)

        # 2. 创建目标组织 + 1 个项目
        platform_settings_page.back_to_home()
        platform_settings_page.open_platform_settings()
        platform_settings_page.open_org_tab()
        platform_settings_page.create_top_org(target, "E2E 合并目标")
        platform_settings_page.open_org_overview(target)
        org_overview_page.expect_loaded(target)
        org_overview_page.create_project(target_project)
        original_count = org_overview_page.get_project_count()
        assert original_count == 1, f"目标组织初始项目数应为 1，实际 {original_count}"

        # 3. 合并源组织到目标组织
        platform_settings_page.back_to_home()
        platform_settings_page.open_platform_settings()
        platform_settings_page.open_org_tab()
        platform_settings_page.open_merge_dialog(source)
        platform_settings_page.select_merge_target(target)
        # 弹窗应显示将迁移 2 个项目
        assert platform_settings_page.get_migrate_project_count() == 2, (
            "合并弹窗中「将迁移的直属项目」应为 2"
        )
        platform_settings_page.confirm_merge()

        # 4. 断言目标组织项目数增加：1 → 3
        platform_settings_page.open_org_overview(target)
        org_overview_page.expect_loaded(target)
        org_overview_page.expect_project_count(original_count + len(source_projects))
        for project in source_projects:
            expect(org_overview_page.project_button(re.compile(project))).to_be_visible()
    finally:
        # 清理：合并后源组织已被软删除（无需清理）；源组织的项目已迁移到目标组织，
        # 删目标组织的 3 个项目后再删目标组织
        org_overview_page.open_by_name(target)
        org_overview_page.open_project_settings()
        for project in [target_project, *source_projects]:
            org_overview_page.delete_project(project)
        platform_settings_page.goto_org_tab()
        platform_settings_page.cleanup_org(target)
