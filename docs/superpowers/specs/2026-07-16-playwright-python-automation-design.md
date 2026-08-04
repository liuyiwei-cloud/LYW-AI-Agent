# Playwright Python Automation 技能设计

## 目标

创建全局个人技能 `playwright-python-automation`，用于指导 Codex 编写健壮、可维护的 Python Playwright 自动化代码。技能优先依据本地 `D:\GitHub\playwright-main` 中的官方源码、API 文档和 Python 示例，避免凭记忆猜测不确定的 API。

## 安装位置

技能安装到：

`C:\Users\Administrator\.codex\skills\playwright-python-automation`

技能对所有工作区可用，不修改 `D:\GitHub\playwright-main` 的源码。

## 文件结构

```text
playwright-python-automation/
├── SKILL.md
├── agents/
│   └── openai.yaml
└── references/
    ├── source-lookup.md
    └── async-patterns.md
```

不创建额外脚本或资产目录，避免引入当前需求不需要的维护成本。

## 触发范围

当用户要求使用 Python 与 Playwright 完成以下任务时触发：

- 浏览器自动化脚本
- 页面导航、元素定位、点击、填写和等待
- 登录、会话状态、Cookie 或浏览器上下文管理
- 网页抓取、下载、截图或后台静默运行
- 将同步 Playwright 代码改写为异步代码
- 排查或确认 Python Playwright API 用法
- 提升现有 Playwright 脚本的异常处理和资源释放能力

## 核心工作流

1. 明确目标页面、浏览器类型、运行环境和输出要求；缺少必要信息时先提问，不盲目生成大段代码。
2. 默认使用 `asyncio` 与 `playwright.async_api.async_playwright`。
3. 遇到不确定 API 时，先使用系统命令检索本地 Playwright 文档和源码。
4. 根据本地官方示例确认方法名称、参数和异步调用方式后再编写代码。
5. 为浏览器、BrowserContext 和 Page 配置完整生命周期管理。
6. 为导航、定位、点击、填写、下载等关键步骤添加针对性的异常捕获。
7. 在关键逻辑节点添加清晰的中文注释，并使用日志提供可诊断信息。
8. 输出前检查资源关闭、超时设置、异常传播和静默运行兼容性。

## 本地资料优先级

按以下顺序查阅 `D:\GitHub\playwright-main`：

1. `docs\src\api\`：公共 API 定义与参数说明。
2. `docs\src\*-python.md`：Python 专用指南和示例。
3. `docs\src\library-python.md`：Python Library 使用方式。
4. `docs\src\codegen.md`：官方生成的异步 Python 结构。
5. `packages\isomorphic\codegen\python.ts`：Python 代码生成逻辑。
6. 相关测试文件：用于确认边缘行为和实际调用顺序。

技能不复制完整官方文档。每次遇到不确定 API 时动态检索本地目录，以降低上游更新造成的内容过期风险。

## 代码规范

### 异步结构

- 优先使用 `async def main()` 和 `asyncio.run(main())`。
- 优先使用 `async with async_playwright() as playwright` 管理 Playwright 生命周期。
- 所有异步 Playwright API 必须正确使用 `await`。

### 上下文配置

- 显式创建 `BrowserContext`，不直接依赖默认页面状态。
- 根据任务合理配置 viewport、locale、timezone、user agent、下载权限、HTTPS 忽略策略和持久化状态。
- 除非用户明确要求，不默认关闭浏览器安全机制或添加规避检测参数。

### 异常处理

- 页面导航、元素定位、点击、填写和下载等关键步骤必须使用 `try-except`。
- 优先区分 `playwright.async_api.TimeoutError`、`playwright.async_api.Error` 与未知异常。
- 捕获异常后记录操作名称、目标 URL 或定位器等上下文。
- 不使用空的 `except`，不在没有日志的情况下静默吞掉异常。
- 可恢复步骤失败时继续执行；无法恢复的初始化或业务错误应在清理资源后重新抛出或返回明确失败状态。

### 资源释放

- 浏览器和上下文必须安全关闭。
- 使用 `try-finally` 保证异常路径也执行清理。
- 关闭资源时单独容错，避免清理异常覆盖原始业务异常。

### 可读性

- 在初始化、导航、交互、结果处理、异常处理和资源清理等关键节点添加中文注释。
- 使用语义明确的变量名和函数名。
- 将重复或独立的页面操作拆分为异步函数，但避免不必要的抽象。

## 参考文件职责

### `references/source-lookup.md`

- 提供 PowerShell 下的 `rg`、`rg --files` 和 `Get-Content` 检索示例。
- 说明如何从 API 类名、方法名和 Python 示例定位本地官方资料。
- 规定搜索无结果时先说明证据不足，再决定是否扩大搜索范围。

### `references/async-patterns.md`

- 提供一个完整且可复制的异步脚本骨架。
- 展示 Browser、BrowserContext 和 Page 的创建与关闭顺序。
- 展示导航、定位、点击和结果获取的分层异常处理。
- 展示日志、超时和失败返回值的推荐模式。
- 示例中的关键逻辑包含中文注释。

## UI 元数据

`agents/openai.yaml` 使用以下语义：

- 显示名称：`Playwright Python 自动化`
- 简短说明：基于本地官方源码生成健壮的异步 Playwright Python 代码。
- 默认提示：要求使用本技能完成 Python Playwright 自动化，并在 API 不确定时检索本地 `playwright-main`。

## 验证方式

1. 使用 `skill-creator` 的 `quick_validate.py` 验证技能目录。
2. 检查 YAML frontmatter 只包含 `name` 和 `description`。
3. 检查技能名称只使用小写字母和连字符。
4. 检查描述包含 Python、Playwright、异步、浏览器自动化和 API 查询等触发词。
5. 检查所有本地路径存在，所有检索命令适用于 PowerShell。
6. 检查异步模板语法，并确认关键操作具有异常处理和中文注释。

## 非目标

- 不修改或构建 Playwright 本体。
- 不把技能限制为某个网站或某项业务。
- 不默认实现反爬绕过、验证码规避或浏览器指纹伪装。
- 不维护 Playwright API 的静态完整副本。
- 不在未经用户要求的情况下访问线上文档替代本地资料。
