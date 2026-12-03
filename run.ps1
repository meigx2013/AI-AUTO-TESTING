# ============================================================
# ASDM E2E 测试运行脚本（Playwright + pytest + Allure）
# ============================================================
#
# 用法示例：
#   .\run.ps1                              默认 test2 环境，运行全部用例
#   .\run.ps1 -Env test1                   测试环境 1，运行全部用例（增删改查）
#   .\run.ps1 -Env test2                   测试环境 2，运行全部用例（增删改查）
#   .\run.ps1 -Env sit                     测试环境 sit，普通用户，跑 tests/asdm 用例
#   .\run.ps1 -Env sit-admin               测试环境 sit，超级管理员，跑 tests/asdm_admin 用例
#   .\run.ps1 -Env saas                    生产环境，只跑 query 标记的只读用例
#   .\run.ps1 -Env test2 -Headed           有头模式，弹出浏览器窗口看操作过程
#   .\run.ps1 -Env test2 -Headed -SlowSeconds 1  有头 + 每步慢放 1 秒
#   .\run.ps1 -Env test2 -Report           运行后自动打开 Allure 网页报告
#   .\run.ps1 -k test_link_resource        只跑匹配表达式的用例（大小写不敏感，等同 -K）
#   .\run.ps1 -k MCP -PytestArgs '--maxfail=1','-q'   额外 pytest 参数用数组透传
#
# 参数说明：
#   -Env          运行环境：test1 / test2 / sit / sit-admin / saas（默认 test2）。
#                 会写入环境变量 TEST_ENV，由 config/read_config.py 读取，
#                 再从 config/config.ini 拿到对应环境的 base_url / email / password。
#                 sit 与 sit-admin 是同一站点的普通用户 / 超级管理员两个权限，
#                 分别跑 tests/asdm 与 tests/asdm_admin 目录下的用例；
#                 saas 为生产环境，conftest 会自动跳过非 query 标记的用例。
#   -Headed       有头模式。默认无头（浏览器在后台跑，看不到界面）。
#   -SlowSeconds  放慢操作速度，单位"秒"（可写小数，如 0.5），内部换算成毫秒。
#   -Report       测试结束后启动 Allure 服务并打开报告网页。
#
# 前置条件：
#   - 系统 Python 3.9 + 已安装 requirements.txt 中的依赖
#   - Allure CLI 位于 tools/allure/（已随工程配置好）
#
# 说明：
#   每条用例都会独立登录一次（规约要求"用例隔离，不共享登录态"），
#   属正常行为。mutation 用例自带测试数据创建与清理，运行后不留垃圾数据。
# ============================================================

param(
    [ValidateSet('test1', 'test2', 'sit', 'sit-admin', 'saas')]
    [string]$Env = 'test2',          # 运行环境：test1 / test2 / sit / sit-admin / saas
    [switch]$Headed,                 # 是否弹出浏览器窗口
    [double]$SlowSeconds = 0,        # 每步慢放秒数（0 表示不慢放）
    [switch]$Report,                 # 是否打开 Allure 报告
    [string]$K = '',                 # pytest -k 表达式，如 test_link_resource
    [string[]]$PytestArgs = @()      # 其余 pytest 参数：-PytestArgs '--maxfail=1','-q'
)

# 写入环境变量，供 config/read_config.py 读取当前环境
$env:TEST_ENV = $Env

# 切换到脚本所在目录（项目根目录），保证相对路径正确
Set-Location $PSScriptRoot

# 拼接 pytest 命令行参数
$args = @()
if ($Headed) { $args += '--headed' }  # 有头模式
if ($SlowSeconds -gt 0) {
    $slowMs = [int]($SlowSeconds * 1000)  # 秒 → 毫秒（--slowmo 只认毫秒整数）
    $args += '--slowmo'
    $args += "$slowMs"
}
if ($K) { $args += @('-k', $K) }  # PowerShell 参数名大小写不敏感：-k 与 -K 等价
$args += $PytestArgs

# 按环境选择用例目录：sit-admin 跑超管用例，其余环境跑普通用例
# conftest 的环境守卫会再做一层兜底，防止手动全量跑时串环境
$testPath = if ($Env -eq 'sit-admin') { 'tests/asdm_admin' } else { 'tests/asdm' }

# 执行测试；pytest.ini 已配置 trace/视频/截图/Allure 数据输出
python -m pytest $testPath -v @args

# 按需启动 Allure 报告服务（会阻塞，需手动关闭）
if ($Report) {
    & "$PSScriptRoot\tools\allure\bin\allure.bat" serve allure-results
}
