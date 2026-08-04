import requests
import sys
import os
from dotenv import load_dotenv

# 执行加载 .env 文件中的环境变量
load_dotenv()

# 从环境变量获取 WxPusher 的应用凭证与用户 UID
WXPUSHER_TOKEN = os.getenv("WXPUSHER_TOKEN")
WXPUSHER_UID = os.getenv("WXPUSHER_UID")

def send_wechat_msg(content):
    """
    发送消息至 WxPusher 移动端 APP 的独立函数
    为了兼容已有的接口和业务逻辑，保持原函数名不变
    """
    if not WXPUSHER_TOKEN or not WXPUSHER_UID:
        print("推送失败：未在环境变量中检测到 WXPUSHER_TOKEN 或 WXPUSHER_UID")
        return False

    url = "https://wxpusher.zjiecode.com/api/send/message"
    headers = {"Content-Type": "application/json"}
    
    # 构造 WxPusher 标准协议体
    payload = {
        "appToken": WXPUSHER_TOKEN,
        "content": content,
        "summary": "智能通勤管家提示",  # 手机通知栏弹出的文本摘要
        "contentType": 3,               # 1为文本，2为HTML，3为支持原生排版的 Markdown
        "uids": [WXPUSHER_UID]
    }
    
    try:
        response = requests.post(url, json=payload, headers=headers, timeout=10)
        result = response.json()
        
        # WxPusher 官方成功的 code 为 1000
        if result.get("code") == 1000:
            print(f"成功推送到 WxPusher App: {content[:20].strip()}...")
            return True
        else:
            print(f"WxPusher 推送失败，状态码: {result.get('code')}, 原因: {result.get('msg')}")
            return False
    except Exception as e:
        print(f"WxPusher 推送异常: {str(e)}")
        return False

if __name__ == "__main__":
    # 支持命令行直接传参调用，方便后续集成到 Linux 定时任务(crontab)
    # 用法：python3 push_service.py "这是一条测试消息"
    if len(sys.argv) > 1:
        msg = sys.argv[1]
        send_wechat_msg(msg)
    else:
        # 默认测试消息，测试 WxPusher 对 Markdown 的原生渲染能力
        test_markdown = """
**📍 智能通勤管家通知服务**

通知链路已成功重构，服务状态切换完毕！

- **当前状态**: `Online`
- **接收终端**: `WxPusher APP`
- **排版引擎**: `Markdown 样式渲染`
- **安全隔离**: `已启用`
        """
        send_wechat_msg(test_markdown.strip())