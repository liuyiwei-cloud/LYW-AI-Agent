from __future__ import annotations

import asyncio
import logging
from typing import Protocol

logger = logging.getLogger(__name__)


class StreamingASR(Protocol):
    async def transcribe_chunk(self, audio_chunk: bytes) -> str: ...

    async def close(self) -> None: ...


class MockStreamingASR:
    """模拟流式 ASR，便于联调 WebSocket；替换为真实 SDK 时保持同一接口。"""

    async def transcribe_chunk(self, audio_chunk: bytes) -> str:
        # 模拟网络/模型处理延迟，避免测试代码误以为调用是同步的。
        await asyncio.sleep(0)
        if not audio_chunk:
            return ""
        return f"[模拟识别片段 {len(audio_chunk)} bytes]"

    async def close(self) -> None:
        await asyncio.sleep(0)


class RealStreamingASR:
    """真实 ASR SDK 的接入占位符。请按供应商协议实现发送和接收逻辑。"""

    def __init__(self, api_key: str):
        # TODO(生产接入): 在此注入 ASR API Key，并创建供应商的流式会话。
        self.api_key = api_key

    async def transcribe_chunk(self, audio_chunk: bytes) -> str:
        raise NotImplementedError("请根据 ASR 供应商 SDK 实现 RealStreamingASR.transcribe_chunk")

    async def close(self) -> None:
        return None
