# 🚀 智能通勤管家 (Smart Commute Manager) 

后端服务为"智能通勤管家"智能体提供核心的数据抓取、定时调度与移动端推送能力。

> ⚠️ **(网络前置要求)：**
>
> 当前 API 服务运行在云服务器上，监听的端口为 **9090**。
>
> 下方的接口地址已统一配置为当前服务器 IP（ `106.55.61.45` ）。

---

## ⚙️ 一、 环境变量与前置配置 (Environment Setup)

在部署服务前，需在项目根目录创建 `.env` 文件，并提供以下基础服务的 API 密钥与系统配置：

| 变量名 | 说明 |
|---|---|
| `TENCENT_API_KEY` | 腾讯位置服务 API Key，用于调用底层接口获取坐标与路径规划。 |
| `HEFENG_API_KEY` | 和风天气 API Key，用于实时天气查询。 |
| `SERVER_SECRET_TOKEN` | 服务器防护 Token，用于基础的安全校验。 |
| `WXPUSHER_TOKEN` | WxPusher 应用凭证 (格式为 `AT_xxx`)，用于触达移动端。 |
| `WXPUSHER_UID` | 接收消息的用户 UID。 |
| `WECOM_WEBHOOK` | 企微机器人 Hook 地址。 |

---

## 🗄️ 二、 数据库结构 (Database Schema)

系统底层依赖 **SQLite** 数据库，主库文件为 `locations.db`。系统首次运行会触发 `init_db()`，自动生成以下两张核心数据表：

### `location_cache` (缓存表)

| 字段 | 类型 | 说明 |
|---|---|---|
| `name` | TEXT (主键) | 地名 |
| `lat` | REAL | 纬度 |
| `lng` | REAL | 经度 |

> 缓存解析过的坐标以降低腾讯 API 调用频次。

### `schedule_tasks` (行程预约任务表)

| 字段 | 类型 | 说明 |
|---|---|---|
| `id` | INTEGER (自增) | 主键 |
| `start_point` | TEXT | 起点 |
| `end_point` | TEXT | 终点 |
| `push_time` | TEXT | 推送时间，格式为 `YYYY-MM-DD HH:MM` |
| `status` | TEXT | 任务状态，默认初始状态为 `pending` |

---

## 🔌 三、 核心接口说明 (API Documentation - 蓝鹰平台配置专区)

在蓝鹰平台编排 Action / Tool Calling 时，请严格按照下方的完整绝对地址和参数格式进行配置：

### 1. 添加预约任务接口

- **完整 URL:** `http://106.55.61.45:9090/api/competition/add_task`
- **HTTP 方法:** `POST`
- **业务描述:** 接收智能体解析后的定时预约指令，落盘至 SQLite 数据库等待后台调度引擎消费。

**请求 Body (JSON):**

| 参数 | 类型 | 说明 |
|---|---|---|
| `start_point` | String | 起点 |
| `end_point` | String | 终点 |
| `push_time` | String | 期望大模型传过来的时间字符串，格式须为 `YYYY-MM-DD HH:MM` (例如 `2026-06-24 08:30`) |

---

### 2. 获取全景环境数据接口

- **完整 URL:** `http://106.55.61.45:9090/api/competition/get_env_data`
- **HTTP 方法:** `POST`
- **业务描述:** 输入起终点，聚合路况与天气信息，直接将透传的 JSON 交给大模型进行深度阅读提纯。

**请求 Body (JSON):**

| 参数 | 类型 | 说明 |
|---|---|---|
| `start_point` | String | 起点 |
| `end_point` | String | 终点 |

> 🚨 **自动告警熔断:** 提取天气数据中的 `text` 字段，若检测到"中雨"、"大雨"或"暴雨"，后端将抢占先机，静默向管理员触发微信异常提醒。

---

### 3. Markdown 报告推送接口

- **完整 URL:** `http://106.55.61.45:9090/api/push_to_wxpusher`
- **HTTP 方法:** `POST`
- **业务描述:** 将 Claude/Codex 大模型最终排版生成的 Markdown 业务报告推送至用户手机端。

**请求 Body (JSON):**

| 参数 | 类型 | 说明 |
|---|---|---|
| `content` | String | 提纯且排版完毕的 Markdown 纯文本 |

---

## ⏱️ 四、 后台调度策略 (Task Runner Engine)

配合蓝鹰平台的 API 交互，本系统服务器后端常驻 `task_runner.py` 调度进程，负责处理生命周期内的任务轮询。日志将实时输出至 `/root/commute_bot/task_runner.log`。包含两套独立轨道：

### 轨道一：精准定时消费

轮询检索 `push_time` 到期且 `status = 'pending'` 的待办任务，触发大模型并更新状态为 `done`。

### 轨道二：上午智能兜底保障

当时间到达 **08:30** 且当日无预约时，自动查询并推送常规通勤报告（佳宝新村 ➡️ 天天拍车）。

---

## 📱 五、 运行效果与终端呈现 (Execution & Terminal Showcase)

得益于极客化的后端调度与大模型的自然语言处理能力，本系统实现了极其优雅的闭环交互体验：

### 场景 1：语义路由与预约静默落盘
![alt text](企业微信截图_17858117715289.png)
当用户输入自然语言指令（如："预约今天 8 月 4 号 14:00 从西安雁塔区到武汉纺织大学的推送"）时，大模型能够精准执行意图识别，自动完成跨年历的时间推算（锁定为基准年 **2026 年**）并提取地点核心词。随后，系统静默调用 `/add_task` 接口落盘，拒绝生成冗长的废话代码，直接以 SRE 极客模板回复：

> ✅ 调度任务已下发落盘！

呈现出极高的系统专业度。

### 场景 2：海量 JSON 提纯与全景环境监控
![alt text](企业微信截图_17858117812520.png)
针对即时路况查询指令（如："查询从陕西省延安市黄陵县到陕西省西安市莲湖区的路况"），后端将腾讯地图与和风天气的海量底层 API 原始 JSON 喂给大模型。大模型充当"数据提纯引擎"，将其转化为结构清晰的 Markdown 极客简报（包含：观测时间、专属问候、全局路由参数、预估耗时/打车费/过路费，以及逐级的 Node 拆解）。

### 场景 3：移动终端跨屏渲染 (WxPusher Native Render)
![alt text](b41201c5b0cae99da3e56e96c3e1cd66_origin(1).jpg)
报告生成后，触发 `/push_to_wxpusher` 接口。最终送达用户手机端的不再是干瘪的纯文本，而是完美兼容 Markdown 语法的富文本视图（带 Emoji、加粗、逻辑缩进的极客早报风格），并附带专属的个性化播报（"早安，艺伟！"），实现了从云端逻辑到移动端视觉的完美闭环交付。

---

## 🛠️ 六、 部署执行 (Deployment)

**启动 API 服务:**
主服务监听在 `0.0.0.0` 端口 `9090`，运行应用主文件启动 Flask 路由。

```bash
python competition_api.py
```
---

## 📂 项目结构

```
commute_bot/
├── competition_api.py    # Flask 主服务，提供核心 API 接口
├── db_service.py         # 数据库服务，负责 SQLite 初始化与读写
├── push_service.py       # 推送服务，对接 WxPusher 与企微机器人
├── schedule_tasks.py     # 调度任务逻辑定义
├── task_runner.py        # 后台调度引擎，常驻轮询进程
├── .env                  # 环境变量配置文件
├── locations.db          # SQLite 数据库文件
└── README.md             # 本文档
```
