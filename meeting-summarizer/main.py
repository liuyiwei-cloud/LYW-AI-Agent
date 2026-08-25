from __future__ import annotations

import asyncio
import logging
from datetime import datetime
from pathlib import Path
from uuid import uuid4

from fastapi import FastAPI, WebSocket, WebSocketDisconnect

from config import settings
from services.asr import MockStreamingASR, RealStreamingASR, StreamingASR
from services.llm import MockMeetingSummarizer, OpenAICompatibleSummarizer, MeetingSummarizer

logging.basicConfig(
    level=getattr(logging, settings.log_level.upper(), logging.INFO),
    format="%(asctime)s %(levelname)s %(name)s - %(message)s",
)
logger = logging.getLogger(__name__)
app = FastAPI(title=settings.app_name)
logger.info("Configured output directory: %s", settings.output_dir)


def create_output_path(output_dir: Path, timestamp: str | None = None) -> Path:
    if timestamp is None:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
        # 时间戳便于人工检索，随机后缀避免高并发或同一微秒内生成时覆盖文件。
        timestamp = f"{timestamp}_{uuid4().hex[:8]}"
    return output_dir / f"meeting_{timestamp}.md"

def build_meeting_markdown(transcript: str, summary: str | None = None) -> str:
    # 即使 LLM 未返回内容，落盘文档也保留固定章节，方便人工补录和后续处理。
    summary = summary or (
        "## 会议目标\n"
        "- 未生成\n\n"
        "## 关键决策\n"
        "- 未生成\n\n"
        "## 待办事项 / Action Items\n"
        "- 未生成\n"
    )
    return (
        "# 会议纪要\n\n"
        "## 原始 ASR 文本\n\n"
        f"{transcript or '（无识别文本）'}\n\n"
        "## LLM 结构化纪要\n\n"
        f"{summary}\n"
    )


def create_asr() -> StreamingASR:
    if settings.asr_mode.lower() == "real":
        # 重要：请在这里替换为真实 ASR 配置/密钥，密钥应来自环境变量或密钥管理系统。
        return RealStreamingASR(api_key="请通过环境变量注入真实 ASR 密钥")
    return MockStreamingASR()


def create_summarizer() -> MeetingSummarizer:
    if settings.llm_api_key:
        return OpenAICompatibleSummarizer(
            api_key=settings.llm_api_key,
            base_url=settings.llm_base_url,
            model=settings.llm_model,
            timeout=settings.llm_timeout_seconds,
        )
    return MockMeetingSummarizer()


async def save_meeting(transcript: str, summary: str) -> Path:
    # 使用线程池执行文件写入，避免大文本保存阻塞事件循环。
    output_dir = settings.output_dir
    output_path = create_output_path(output_dir)

    def write_file() -> None:
        output_dir.mkdir(parents=True, exist_ok=True)
        output_path.write_text(build_meeting_markdown(transcript, summary), encoding="utf-8")

    await asyncio.to_thread(write_file)
    return output_path


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}


@app.websocket("/ws/stream-audio")
async def stream_audio(websocket: WebSocket) -> None:
    await websocket.accept()
    logger.info("WebSocket client connected: %s", websocket.client)
    asr = create_asr()
    transcript_parts: list[str] = []
    transcript_length = 0

    try:
        while True:
            audio_chunk = await websocket.receive_bytes()
            if not audio_chunk:
                continue
            text = await asr.transcribe_chunk(audio_chunk)
            if text and transcript_length < settings.max_transcript_chars:
                remaining = settings.max_transcript_chars - transcript_length
                text = text[:remaining]
                transcript_parts.append(text)
                transcript_length += len(text)
            await websocket.send_json({"type": "transcript", "text": text})
    except WebSocketDisconnect:
        logger.info("WebSocket client disconnected: %s", websocket.client)
    except Exception:
        logger.exception("WebSocket processing failed for client: %s", websocket.client)
    finally:
        try:
            await asr.close()
        except Exception:
            # 清理阶段异常不能阻断已积累文本的总结和落盘。
            logger.exception("Failed to close ASR session for client: %s", websocket.client)
        transcript = "\n".join(transcript_parts)
        if transcript:
            try:
                summarizer = create_summarizer()
                summary = await summarizer.summarize(transcript)
                output_path = await save_meeting(transcript, summary)
                logger.info("Meeting summary saved: %s", output_path)
            except Exception:
                logger.exception("Failed to summarize or save meeting for client: %s", websocket.client)
        else:
            logger.info("No transcript generated; skipping summary for client: %s", websocket.client)

