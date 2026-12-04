"""场景智能体专属 fixture：页面对象 + 合规测试 zip + 生命周期资源。"""

import uuid
import zipfile
from pathlib import Path

import pytest
from playwright.sync_api import Page

from pages.asdm.library.toolsets.toolsets_page import ToolsetsPage


@pytest.fixture
def toolsets_page(logged_in_page: Page, base_url: str) -> ToolsetsPage:
    """场景智能体列表页对象：复用登录态，打开列表页并授予剪贴板权限。"""
    page = ToolsetsPage(logged_in_page, base_url)
    page.open()
    # 授予剪贴板读权限，供复制安装命令用例读取复制内容
    logged_in_page.context.grant_permissions(["clipboard-read", "clipboard-write"])
    return page


def _build_toolset_zip(zip_path: Path) -> None:
    """生成合规的 toolset zip：registry_id 固定、guid 每次唯一、含 skill/ 目录。"""
    readme = (
        "---\r\n"
        f"registry_id: {ToolsetsPage.TOOLSET_REGISTRY_ID}\r\n"
        f"name: {ToolsetsPage.TOOLSET_NAME}\r\n"
        "description: E2E 场景智能体测试资源\r\n"
        f"version: {ToolsetsPage.TOOLSET_VERSION}\r\n"
        f"guid: {uuid.uuid4()}\r\n"
        "entryPoint: README.md\r\n"
        "configType: toolset\r\n"
        "---\r\n"
        "\r\n"
        f"# {ToolsetsPage.TOOLSET_NAME}\r\n"
        "\r\n"
        "用于 E2E 自动化测试的场景智能体。\r\n"
    )
    install = (
        "# 安装说明\r\n"
        "\r\n"
        "使用 ASDM CLI 安装：\r\n"
        "\r\n"
        "```\r\n"
        f"asdm toolset install {ToolsetsPage.TOOLSET_REGISTRY_ID}\r\n"
        "```\r\n"
    )
    sample = "# 示例\r\n"
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("README.md", readme)
        zf.writestr("INSTALL.md", install)
        # skill/ 目录使平台将 zip 识别为场景智能体（toolset）类型
        zf.writestr("skill/sample.md", sample)


@pytest.fixture
def toolset_zip(tmp_path: Path) -> Path:
    """动态生成合规 zip，每次 guid 唯一，避免重复上传冲突。"""
    zip_path = tmp_path / "toolset-e2e-test.zip"
    _build_toolset_zip(zip_path)
    return zip_path


@pytest.fixture
def published_toolset(toolsets_page: ToolsetsPage, toolset_zip: Path) -> None:
    """每条 mutation 用例独立发布一次测试资源，结束后兜底删除，保证可重复运行。"""
    toolsets_page.ensure_toolset_absent()
    toolsets_page.publish_toolset(toolset_zip, category="自定义")
    yield
    toolsets_page.ensure_toolset_absent()
