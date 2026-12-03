"""组织项目独立用例：每个功能一条，互不依赖。"""

import pytest

from pages.asdm.project.projects_page import ProjectsPage


@pytest.mark.mutation
def test_create_project(projects_page: ProjectsPage, project: str) -> None:
    """新建项目后：组织概览出现项目卡片，组织设置的项目列表也能查到。"""
    projects_page.expect_project_visible(project)
    projects_page.open_project_settings(project)
    projects_page.expect_project_row_visible(project)


@pytest.mark.mutation
def test_delete_project(projects_page: ProjectsPage, project: str) -> None:
    """在组织设置的项目列表中删除项目，列表不再出现该项目。"""
    projects_page.open_project_settings(project)
    projects_page.delete_project(project)
    projects_page.expect_project_row_not_visible(project)
