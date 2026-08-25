import asyncio
from pathlib import Path

from main import build_meeting_markdown, create_output_path
from services.asr import MockStreamingASR


def test_mock_asr_returns_deterministic_transcript():
    async def scenario():
        asr = MockStreamingASR()
        first = await asr.transcribe_chunk(b"hello ")
        second = await asr.transcribe_chunk(b"world")
        await asr.close()
        return first, second

    assert asyncio.run(scenario()) == ("[模拟识别片段 6 bytes]", "[模拟识别片段 5 bytes]")


def test_build_meeting_markdown_contains_required_sections():
    markdown = build_meeting_markdown("讨论上线计划")

    assert "## 会议目标" in markdown
    assert "## 关键决策" in markdown
    assert "## 待办事项 / Action Items" in markdown
    assert "讨论上线计划" in markdown


def test_create_output_path_uses_timestamped_meeting_name(tmp_path: Path):
    output_path = create_output_path(tmp_path, "20260812_1337")

    assert output_path.name == "meeting_20260812_1337.md"
    assert output_path.parent == tmp_path


def test_create_output_path_does_not_overwrite_same_second(tmp_path: Path):
    first = create_output_path(tmp_path)
    second = create_output_path(tmp_path)

    assert first != second
