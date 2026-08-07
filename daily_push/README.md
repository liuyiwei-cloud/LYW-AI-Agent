# 🚀 稍后阅读粉碎机 (Read-It-Later Crusher)

---

## 📑 项目简介 (Project Overview)

"稍后阅读粉碎机"是一套专为解决现代人"信息超载与知识焦虑"而设计的全自动化智能体系统。本项目基于 **蓝鹰智能体设计平台 (Blue Eagle)** 编排，底座接入 **Claude / Codex** 等前沿大模型 API。通过自主研发的 **Flask 后端引擎**，实现信息源的静默落盘、大模型深度提纯摘要、以及跨周期的**晨间极客简报**（Markdown 格式）的高效移动端分发。

> **⚠️ 网络前置要求 & 鉴权规范**：当前 API 服务监听端口为 **8080**。
> 系统实施严格的接口安全网关验证。蓝鹰平台在调用任何后端接口时，必须在 HTTP Headers 中携带鉴权令牌：
>
> `Authorization: Bearer lyw_api_2026_xyz`

---

## ⚙️ 一、 环境变量与前置配置 (Environment Setup)

后端服务依赖于稳定的大型关系型数据库与移动端推送服务，请在服务器部署前确认以下配置：

| 配置项 | 示例值 / 说明 |
|---|---|
| `DB_HOST` | `127.0.0.1` (生产环境请替换为云数据库内网 IP) |
| `DB_USER` / `DB_PASS` | MySQL 数据库的读写高权限账号密码 |
| `API_SECRET` | `lyw_api_2026_xyz` (核心网关防护 Token，用于拦截非法恶意请求) |
| `WXPUSHER_APPTOKEN` | `AT_xxxxxxxxxx` (微信推送服务应用凭证) |
| `WXPUSHER_UID` | `UID_xxxxxxxx` (接收推送的终端用户唯一标识) |

---

## 🗄️ 二、 数据库结构 (Database Schema)

底层数据持久化抛弃了轻量级 SQLite，全面升级为**企业级 MySQL** (`utf8mb4` 字符集)，以支撑海量文章的并发存取。

### `article_archive` (知识库核心表)

| 字段名 | 数据类型 | 约束 | 业务说明 |
|---|---|---|---|
| `id` | INT | PRIMARY, AUTO_INC | 主键 ID |
| `user_id` | VARCHAR | NOT NULL | 来源标识 (如蓝鹰平台传参 `blue_eagle_bot`) |
| `original_url` | VARCHAR | NOT NULL | 原文章链接，用于回溯溯源 |
| `title` | VARCHAR | NOT NULL | 文章原标题 |
| `raw_content` | LONGTEXT | 可空 | 大模型抓取/清洗后的原始正文 |
| `purified_summary` | TEXT | NOT NULL | **(核心)** Claude/Codex 提纯后的黄金摘要 |
| `status` | INT | DEFAULT 2 | 状态流转码 (2 代表已处理并落盘归档) |
| `created_at` | TIMESTAMP | DEFAULT NOW() | 记录入库时间，用于晨报的时间切片 |

---

## 🔌 三、 蓝鹰平台 Action 节点 API 接入规范 (API Documentation)

团队在蓝鹰平台进行工作流编排时，请按照以下规范配置 HTTP 工具节点。**注意：每个请求都必须包含正确的 Authorization 头部。**

### 1. 深度提纯落盘接口 (Save Article)

当蓝鹰平台调用 Claude/Codex 提取并总结完一篇文章后，调用此接口将高价值知识落盘。

- **完整 URL**: `http://106.55.61.45:8080/api/save_article`
- **HTTP 方法**: `POST`
- **请求 Body (JSON)**:

| 参数 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `user_id` | String | 否 | 用户或触发源标识 (默认回退至 `coze_bot`，大赛可调整为 `blue_eagle`) |
| `url` | String | 是 | 文章原始链接 |
| `title` | String | 是 | 文章标题 |
| `raw_content` | String | 否 | 原始内容 (便于后续做向量化检索) |
| `summary` | String | 是 | 大模型生成的深度摘要 Markdown 文本 |

### 2. 晨报数据切片拉取接口 (Get Daily Articles)

用于"晨间流水线"，拉取过去 24 小时内所有已读、已提纯的知识切片。

- **完整 URL**: `http://106.55.61.45:8080/api/get_daily_articles`
- **HTTP 方法**: `GET`
- **响应逻辑**:

> 后端利用 `created_at > (NOW() - INTERVAL 1 DAY)` 过滤规则，降序提取 `status = 2` 的所有数据，返回 JSON 数组交由蓝鹰平台的大模型进行二次整合排版。

### 3. WxPusher 移动端富文本渲染接口 (Push to Client)

提供给蓝鹰平台的统一触达通道。大模型完成今日简报排版后，调用此接口推送至用户手机。

- **完整 URL**: `http://106.55.61.45:8080/api/push_to_wxpusher`
- **HTTP 方法**: `POST`
- **请求 Body (JSON)**:

| 参数 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `content` | String | 是 | Claude/Codex 生成的终版 Markdown 纯文本 |

> 💡 **极客渲染支持**: 后端接口中硬编码了 `contentType: 3`，这意味着推送引擎原生支持并会完美解析复杂的 Markdown 语法（加粗、列表、代码块），终端体验极佳。

---

## ⚡ 四、 蓝鹰平台工作流编排架构 (Workflow Architecture)

为了向评委展现项目的完整度，我们的整体运行架构分为两大独立流水线：

### 流水线 A：碎片化信息捕获 (异步碎纸机)

```
[用户输入 URL/文本]
      │
      ▼
[蓝鹰智能体: 网页解析与清洗]
      │
      ▼
[Claude / Codex API 深度思考: 提炼核心观点与行动点]
      │
      ▼
[POST /api/save_article: 永久存入 MySQL 数据库]
```

### 流水线 B：定时极客晨报 (异步发版引擎)

```
[外部 Cron 引擎: trigger_workflow.py] ──(每天早晨 7:30 触发蓝鹰 API)
      │
      ▼
[蓝鹰智能体启动] ──(调用 GET /api/get_daily_articles 拉取昨日全部摘要)
      │
      ▼
[Claude / Codex API 并发整合: 生成《今日阅读极客简报》]
      │
      ▼
[POST /api/push_to_wxpusher: 透传至微信端]
```

---