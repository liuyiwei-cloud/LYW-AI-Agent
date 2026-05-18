import pymysql
import requests
import json
from datetime import datetime, timedelta

# --- 配置保持不变 ---
CORP_ID = 'wwbb26fdf7a682620c'
CORP_SECRET = 'qwvgQQeGIIjXHBZB3u82XZd1ICBqaXpxHiUsQPAIPhk'
AGENT_ID = 1000002

DB_CONFIG = {
    'host': '127.0.0.1',
    'user': 'root',
    'password': 'Lyw99wxy.....',
    'database': 'personal_ai_db',
    'charset': 'utf8mb4',
    'use_unicode': True
}

def get_access_token():
    url = f"https://qyapi.weixin.qq.com/cgi-bin/gettoken?corpid={CORP_ID}&corpsecret={CORP_SECRET}"
    try:
        res = requests.get(url).json()
        return res.get("access_token")
    except Exception: return None

def send_markdown_chunk(token, content):
    """发送单条 Markdown 消息"""
    url = f"https://qyapi.weixin.qq.com/cgi-bin/message/send?access_token={token}"
    payload = {
        "touser": "@all",
        "msgtype": "markdown",
        "agentid": AGENT_ID,
        "markdown": {"content": content}
    }
    requests.post(url, data=json.dumps(payload))

def push_report():
    print(f"[{datetime.now()}] 正在启动分段投递简报引擎...")
    
    # 1. 捞取数据
    yesterday = datetime.now() - timedelta(days=1)
    articles = []
    try:
        conn = pymysql.connect(**DB_CONFIG)
        with conn.cursor() as cursor:
            cursor.execute("SET NAMES utf8mb4")
            sql = "SELECT title, original_url, purified_summary FROM article_archive WHERE status = 2 AND created_at > %s ORDER BY created_at DESC"
            cursor.execute(sql, (yesterday,))
            articles = cursor.fetchall()
    finally:
        if 'conn' in locals(): conn.close()

    if not articles: return

    # 2. 获取 Token
    token = get_access_token()
    if not token: return

    # 3. 分段逻辑：控制在 1900 字节以内（预留安全余量）
    date_str = datetime.now().strftime('%m月%d日')
    current_chunk = f"## ☕ 早安！{date_str} 通勤简报\n> 昨日共粉碎 {len(articles)} 篇干货，由于内容较长，将分段推送：\n\n---\n"
    
    for idx, (title, url, summary) in enumerate(articles, 1):
        item_md = f"### {idx}. [{title}]({url})\n{summary}\n\n---\n"
        
        # 检查如果加上这一条，是否会超过企微限制 (2048字节)
        # 这里用 1900 字符作为阈值比较稳妥
        if len((current_chunk + item_md).encode('utf-8')) > 1900:
            # 先发掉当前的，再开新的一条
            send_markdown_chunk(token, current_chunk)
            current_chunk = f"### {idx}. [{title}]({url})\n{summary}\n\n---\n"
        else:
            current_chunk += item_md

    # 发送最后剩余的部分
    if current_chunk:
        current_chunk += "\n*💪 保持饥饿，今天也要元气满满！*"
        send_markdown_chunk(token, current_chunk)
    
    print(">>> 所有分段投递完成！")

if __name__ == '__main__':
    push_report()
