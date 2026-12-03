---
title: "ASDM-SIT-001 组织删除后仍在树中"
tags: [缺陷, ASDM, 平台级设置, 组织管理]
created: 2026-12-03
status: 待修复
severity: 待评估
---

# ASDM-SIT-001 组织删除后仍在树中

## 1. 缺陷摘要

- **环境**：SIT 超管（`sit-admin`），`https://asdm-sit.leansoftx.com/server/_settings?tab=Collections`
- **模块**：平台级设置 → 组织 Tab
- **操作**：通过组织树的「组织操作 → 删除」删除一个无子组织的顶层组织
- **预期结果**：删除成功后，该组织从组织树中消失
- **实际结果**：删除确认弹窗关闭，但组织仍显示在组织树中；切到「已删除」筛选也看不到该组织
- **严重程度**：待评估（影响删除功能正确性与列表一致性）

## 2. 复现步骤

1. 用超管账号登录 SIT，进入 `/server/_settings?tab=Collections`。
2. 点击「创建顶层组织」，填写组织名（如 `E2E组织-xxxxxxxx`），点击「创建」。
3. 确认新组织出现在组织树中。
4. 点击该组织行的「组织操作」（⋯按钮）。
5. 选择「删除」，在确认弹窗中点击「确认删除」。
6. 观察组织树。

## 3. 页面证据

> [!important] 证据来源
> Playwright MCP 真实页面操作，2026-12-03。

- **页面 URL**：`https://asdm-sit.leansoftx.com/server/_settings?tab=Collections`
- **删除确认弹窗文本**：
  ```text
  删除组织
  确定要删除组织「E2E源组织-3B2DEDD0」吗？
  取消
  确认删除
  ```
- **按钮状态**：确认删除按钮 `enabled`，点击后弹窗关闭（无报错提示）。
- **删除后观察**：
  - 组织树中仍可定位到 `get_by_role("button", name="E2E源组织-3B2DEDD0", exact=True)`，count=1；
  - 切换到 `已删除` 筛选后，该组织 count=0；
  - 切回 `正常` 筛选后，该组织 count=1。
- **截图**：`test-results/` 下对应失败用例截图（由 `--screenshot=only-on-failure` 自动落盘，文件名含用例名）。

## 4. 关联用例

- `tests/asdm_admin/test_admin_organization.py::test_delete_org_removes_from_tree`
  - 已打 `@pytest.mark.pending_bug` 标记
  - 按正确预期断言「删除后组织从树中消失」
  - 当前会失败，缺陷修复后移除该标记

## 5. 排除项

- 不是「软删除设计」：若为软删除，应在「已删除」筛选中可见，但实际不可见。
- 不是「异步刷新」：删除后等待 1 秒以上仍未消失。
- 不是「权限不足」：超管账号有删除权限，确认按钮 enabled 且无失败提示。

## 6. 待跟踪

- [ ] 产品/开发确认是否为已知设计或缺陷
- [ ] 确认修复版本
- [ ] 修复后重跑 `test_delete_org_removes_from_tree` 并移除 `pending_bug` 标记
