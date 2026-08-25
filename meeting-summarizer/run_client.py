import asyncio
import json
import time
from pathlib import Path

import websockets


async def main() -> None:
    async with websockets.connect("ws://127.0.0.1:8000/ws/stream-audio") as websocket:
        await websocket.send(b"first audio chunk")
        print("收到：", json.loads(await websocket.recv()))

        await websocket.send(b"second audio chunk")
        print("收到：", json.loads(await websocket.recv()))

    print("WebSocket 已关闭，等待服务端生成会议纪要...")


output_dir = Path("outputs")
output_dir.mkdir(parents=True, exist_ok=True)
files_before = set(output_dir.glob("meeting_*.md"))
asyncio.run(main())

files: list[Path] = []
for _ in range(50):
    # 服务端在 WebSocket 关闭后才开始调用 LLM 和写文件，需要等待异步落盘完成。
    files = sorted(set(output_dir.glob("meeting_*.md")) - files_before)
    if files:
        break
    time.sleep(0.1)

if files:
    latest_file = files[-1]
    print(f"会议纪要已生成：{latest_file}")
    print(latest_file.read_text(encoding="utf-8"))
else:
    print("暂时没有找到本次运行生成的会议纪要文件。")

