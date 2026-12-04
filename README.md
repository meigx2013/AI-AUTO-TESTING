# ASDM AI 自动化测试

基于 **Python + pytest + Playwright + Allure** 的 Web UI 自动化测试工程，当前覆盖「智能体空间」的创建、资源关联、运行、搜索与删除，以及「组织项目」的创建与删除。

## 目录结构

```
AI-AUTO-TESTING/
├── config/                     环境配置
│   ├── config.ini              test1 / test2 / sit / saas 的地址、账号、超时
│   ├── read_config.py          读取 TEST_ENV，对外暴露 BASE_URL / EMAIL / PASSWORD 等
│   └── storage_state/          Playwright 登录态文件（gitignore，不入库）
├── utils/                      公共工具
│   └── storage_state_manager.py  storageState 保存、校验、失效重登、清理
├── pages/                      Page Object 页面层
│   ├── base_page.py            所有页面对象基类（open、URL 断言）
│   └── asdm/
│       ├── login_page.py       登录（DOM 就绪即返回 + 超时重试）
│       ├── workspace/
│       │   ├── workspaces_page.py        列表页：新建、搜索、删除
│       │   └── workspace_detail_page.py  详情页：资源关联、触发运行
│       └── project/
│           └── projects_page.py          组织项目：控制台进入、新建、设置页校验/删除
├── tests/                      用例层
│   ├── conftest.py             公共 fixture / hook：超时、环境过滤、失败截图
│   └── asdm/
│       ├── conftest.py         登录态 fixture（每条用例独立上下文）
│       ├── workspace/
│       │   ├── conftest.py     临时智能体空间 fixture（创建 → 使用 → 清理）
│       │   └── test_workspace_flow.py  业务用例，只做流程编排与断言
│       └── project/
│           ├── conftest.py     临时组织项目 fixture（创建 → 使用 → 清理）
│           └── test_project_flow.py    项目创建/删除用例
├── pytest.ini                  pytest 参数、标记、Allure 输出配置
├── run.ps1                     Windows 一键运行脚本
├── requirements.txt            Python 依赖
└── tools/                      本地工具目录（Allure CLI 不入库，见安装说明）
```

## 分层约定

- `pages/` 只封装页面操作和页面断言；`tests/` 只做流程编排和业务断言。
- 定位器优先级：`get_by_role` > `get_by_label` > `get_by_placeholder` > `get_by_text`，尽量避免硬写 XPath/CSS。
- 每条用例独立浏览器上下文，复用 storageState 登录态（失效自动重登并刷新 state）；独立创建临时智能体空间，结束后删除。
- 组织项目用例使用桌面视口（1440×900）：平台在窄屏会把左侧栏收进抽屉，导致「组织单元设置」入口不可见。
- 用例标记：
  - `@pytest.mark.query`：只读用例，生产环境（saas）可安全执行。
  - `@pytest.mark.mutation`：增删改、关联、触发运行，仅测试环境执行；saas 环境由 `conftest.py` 自动跳过。
- 失败时自动附加整页截图到 Allure；trace / video / screenshot 由 `pytest.ini` 配置保留。
- 资源关联用例**不写死资源名**：运行时从弹窗「可选资源」面板读取实际可关联资源；若无可选资源，直接报出可读错误（提示先准备资源），并附上弹窗内容。

## 安装

环境要求：Python 3.9+，Windows（运行脚本为 PowerShell）。

```powershell
# 1. 创建并激活虚拟环境（可选但推荐）
python -m venv .venv
.\.venv\Scripts\Activate.ps1

# 2. 安装 Python 依赖
pip install -r requirements.txt

# 3. 安装 Playwright 浏览器
python -m playwright install chromium

# 4. 安装 Allure CLI（见下节）
```

### Allure CLI 安装

`tools/allure/` 未入库，请自行安装任一方式：

```powershell
# 方式一：Scoop
scoop install allure

# 方式二：Chocolatey
choco install allure

# 方式三：手动下载 https://github.com/allure-framework/allure2/releases
#        解压后把 <allure-home>/bin 加入 PATH
allure --version   # 验证安装成功
```

报告数据由 pytest 写入 `allure-results/`；运行 `.\run.ps1 -Report` 会在测试结束后自动启动 Allure 服务。也可手动查看：

```powershell
allure serve allure-results
```

## 配置环境

编辑 `config/config.ini` 中对应环境的 `base_url / email / password / timeout_ms`，然后通过 `-Env` 选择。`org_name` 为组织项目用例的目标组织，留空时自动取控制台导航里的第一个组织：

| 环境 | 说明 |
| --- | --- |
| `test1` / `test2` / `sit` | 测试环境，执行全部用例 |
| `saas` | 生产环境，自动只执行 `query` 标记的只读用例 |

## 运行

```powershell
.\run.ps1                                  # 默认 test2，无头全量运行（不慢放）
.\run.ps1 -Env test2 -Headed               # 有头模式调试
.\run.ps1 -Env test2 -Headed -SlowSeconds 1 # 每步慢放 1 秒
.\run.ps1 -k test_link_resource            # 只跑资源关联用例
.\run.ps1 -k MCP                           # 按用例名关键字筛选
.\run.ps1 -k MCP -PytestArgs '--maxfail=1','-q'  # 透传其他 pytest 参数
.\run.ps1 -Report                          # 运行后自动打开 Allure 报告
```

也可以直接调用 pytest：

```powershell
$env:TEST_ENV = 'test2'
python -m pytest tests/asdm -v --tb=short
python -m pytest tests/asdm -m query      # 只跑只读用例，可在生产环境执行
```

## 录制脚本

```powershell
python -m playwright codegen https://asdm-sit.leansoftx.com/portal/
```

## 查看报告与失败产物

- Allure 报告数据：`allure-results/`
- 失败 trace / 视频 / 截图：`test-results/`（仅失败时保留）
- 运行产物均已加入 `.gitignore`，不会入库。
