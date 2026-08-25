from __future__ import annotations

import logging
from typing import Protocol

from openai import AsyncOpenAI

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """你是一名专业会议秘书。请将输入的会议 ASR 原文整理为简洁、准确的 Markdown 会议纪要。
必须包含以下三级标题，且不得遗漏：
## 会议目标
## 关键决策
## 待办事项 / Action Items
待办事项必须使用项目符号，并尽量标注负责人和截止时间；原文没有明确内容时请写“未明确”。不要凭空编造事实。"""


class MeetingSummarizer(Protocol):
    async def summarize(self, transcript: str) -> str: ...


class MockMeetingSummarizer:
    async def summarize(self, transcript: str) -> str:
        return build_mock_summary(transcript)


class OpenAICompatibleSummarizer:
    """调用 OpenAI 兼容 Chat Completions 接口的异步实现。"""

    def __init__(self, api_key: str, base_url: str, model: str, timeout: float):
        # 重要：生产环境请通过 LLM_API_KEY 环境变量注入密钥，禁止将密钥硬编码提交到仓库。
        self.client = AsyncOpenAI(api_key=api_key, base_url=base_url, timeout=timeout)
        self.model = model

    async def summarize(self, transcript: str) -> str:
        response = await self.client.chat.completions.create(
            model=self.model,
            temperature=0.2,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": transcript},
            ],
        )
        content = response.choices[0].message.content
        if not content:
            raise RuntimeError("LLM 返回了空的会议纪要")
        return content.strip()


def build_mock_summary(transcript: str) -> str:
    return (
        "# 会议纪要\n\n"
        "## 会议目标\n"
        "- 基于 ASR 原文整理本次会议内容。\n\n"
        "## 关键决策\n"
        f"- 暂无真实 LLM 分析；原始识别内容：{transcript or '无'}\n\n"
        "## 待办事项 / Action Items\n"
        "- 负责人：未明确；事项：使用真实 LLM API 生成正式纪要；截止时间：未明确。\n"
    )
