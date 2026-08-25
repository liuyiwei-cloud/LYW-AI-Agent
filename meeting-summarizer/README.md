# meeting-summarizer

一个基于 FastAPI WebSocket 的“流式 ASR + LLM 会议纪要”后端示例。

## 功能

- `GET /health`：健康检查。
- `WS /ws/stream-audio`：接收二进制音频分片，返回模拟/真实 ASR 文本事件。
- 客户端关闭 WebSocket 后，服务端总结全文并保存到 `OUTPUT_DIR`。
- 默认使用模拟 ASR 和模拟 LLM；配置 `LLM_API_KEY` 后自动使用 OpenAI 兼容接口。

> “停止发送音频”本身不会触发会议结束；当前协议以客户端关闭 WebSocket 连接表示会议结束。若需要显式结束，可后续增加 JSON 控制帧。

## 上传到 OpenCloudOS

将本目录上传到服务器后执行：

```bash
cd /root/meeting-summarizer
chmod +x setup.sh start.sh
./setup.sh
./start.sh
```

或直接启动：

```bash
source /root/meeting-summarizer/.venv/bin/activate
uvicorn main:app --host 0.0.0.0 --port 8000
```

请在腾讯云安全组放行 TCP `8000`，并建议使用 Nginx + TLS 反向代理，不要直接暴露生产 API 密钥。

## Windows 本地运行

PowerShell 中执行：

```powershell
cd D:\GitHub\meeting-summarizer
\.venv\Scripts\python.exe -m pip install -r requirements.txt
$env:OUTPUT_DIR = "D:\GitHub\meeting-summarizer\outputs"
$env:LLM_API_KEY = ""
\.venv\Scripts\python.exe -m uvicorn main:app --host 127.0.0.1 --port 8000
```

然后访问 `http://127.0.0.1:8000/health`。本地调试时必须覆盖 `OUTPUT_DIR`，否则默认的 Linux 路径 `/root/meeting-summarizer/outputs` 不适用于 Windows。

## 配置

复制 `.env.example` 为 `.env`，重点配置：

- `LLM_API_KEY`：兼容 OpenAI Chat Completions 的 API 密钥。
- `LLM_BASE_URL`：第三方兼容接口的 `/v1` 地址。
- `LLM_MODEL`：模型名称。
- `ASR_MODE=mock`：默认模拟 ASR；真实接入需实现 `services/asr.py` 的 `RealStreamingASR`。
- `OUTPUT_DIR`：Markdown 输出目录。

## ASR 客户端协议

客户端向 `/ws/stream-audio` 连续发送二进制音频帧。每帧收到：

```json
{"type":"transcript","text":"..."}
```

客户端关闭连接后，服务端在输出目录生成：

```text
meeting_YYYYMMDD_HHMMSS.md
```
