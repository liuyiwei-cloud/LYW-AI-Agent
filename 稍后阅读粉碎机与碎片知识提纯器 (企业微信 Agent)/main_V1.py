from flask import Flask, request
from wechatpy.enterprise.crypto import WeChatCrypto
from wechatpy.exceptions import InvalidSignatureException
from wechatpy.enterprise import parse_message, create_reply
import pymysql
import requests
from bs4 import BeautifulSoup
import re
import sys
import threading
from openai import OpenAI
import json
import os
import pdfplumber

# --- 1. 企业微信基础配置 ---
TOKEN = 'uIjcUBn57xuMShaXr7uri7GUH96e'
AES_KEY = 'KtoAUgyIjE0BqUmWv3ZoB57TOo7xcNw3Rfm0qdsOJWg'
CORP_ID = 'wwbb26fdf7a682620c'

# 主动发消息所需的凭证
CORP_SECRET = 'qwvgQQeGIIjXHBZB3u82XZd1ICBqaXpxHiUsQPAIPhk' 
AGENT_ID = 1000002           

# --- 2. 数据库配置 ---
DB_CONFIG = {
    'host': '127.0.0.1',
    'user': 'root', 
    'password': 'Lyw99wxy.....', # ⚠️ 记得补全你的宝塔真实密码
    'database': 'personal_ai_db',
    'charset': 'utf8mb4'
}

crypto = WeChatCrypto(TOKEN, AES_KEY, CORP_ID)
app = Flask(__name__)

def extract_url(text):
    url_pattern = r'https?://[^\s]+'
    match = re.search(url_pattern, text)
    return match.group(0) if match else None

def get_article_content(url):
    """全自动多路抓取引擎：智能识别容器 + 降级穿透"""
    try:
        platform = get_platform_from_url(url)
        my_cookie = get_cookie_from_db(platform)
        
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8'
        }
        
        # ==========================================
        # 🚀 引擎 A：光速直连模式（无论有无 Cookie，先硬抓一把试试）
        # ==========================================
        if my_cookie:
            headers['Cookie'] = my_cookie
            
        print(f">>> 启动 [直连引擎] 抓取: {url}", flush=True)
        res = requests.get(url, headers=headers, timeout=10)
        
        if res.status_code == 200 and len(res.text) > 1000:
            soup = BeautifulSoup(res.text, 'html.parser')
            
            # 兼容微信特殊标题机制
            title_tag = soup.find('meta', property='og:title')
            title = title_tag['content'] if title_tag else (soup.title.string if soup.title else "未知标题")
            
            # 🎯 核心武器库：各大平台的正文容器特征
            article_body = (
                soup.find('div', id='js_content') or      # 微信公众号
                soup.find('div', id='content_views') or   # CSDN
                soup.find('div', class_='RichText') or    # 知乎
                soup.find('div', class_='article-content') or # 掘金
                soup.body                                 # 兜底方案
            )
            
            if article_body:
                # 剔除掉代码块里的行号等杂质
                for noise in article_body.find_all(['script', 'style', 'noscript']):
                    noise.decompose()
                    
                paragraphs = [p.get_text().strip() for p in article_body.find_all(['p', 'section', 'h1', 'h2', 'h3']) if p.get_text().strip()]
                content = "\n".join(paragraphs)
                
                if len(content) > 200:
                    print(f">>> [直连引擎] 完美解析！文本长度: {len(content)}", flush=True)
                    return title.strip(), content[:6000]
            print(">>> [直连引擎] 提取内容异常，触发降级保护...", flush=True)

        # ==========================================
        # 🛡️ 引擎 B：Jina 穿透模式（保底降级）
        # ==========================================
        print(f">>> 启用 [Jina 引擎] 保底抓取...", flush=True)
        jina_url = f"https://r.jina.ai/{url}"
        
        if 'Cookie' in headers: del headers['Cookie']
            
        res_jina = requests.get(jina_url, headers=headers, timeout=15)
        if res_jina.status_code == 200:
            content = res_jina.text
            title = "未知标题"
            for line in content.split('\n'):
                if line.startswith('Title:'):
                    title = line.replace('Title:', '').strip()
                    break
            return title, content[:6000]
            
        return None, None
        
    except Exception as e:
        print(f"!!! 网页抓取失败: {e}", flush=True)
        return None, None

# --- 1. 下载与解析 PDF 的核心函数 ---
def download_wecom_file(file_id):
    """从企微下载文件"""
    token_url = f"https://qyapi.weixin.qq.com/cgi-bin/gettoken?corpid={CORP_ID}&corpsecret={CORP_SECRET}"
    try:
        token_res = requests.get(token_url).json()
        access_token = token_res.get("access_token")
        if not access_token: return None
        
        download_url = f"https://qyapi.weixin.qq.com/cgi-bin/media/get?access_token={access_token}&media_id={file_id}"
        res = requests.get(download_url)
        # 存入临时目录
        file_path = f"/tmp/{file_id}.pdf"
        with open(file_path, "wb") as f:
            f.write(res.content)
        return file_path
    except Exception as e:
        print(f"!!! 下载失败: {e}", flush=True)
        return None

def extract_pdf_text(file_path):
    """提取 PDF 文字"""
    try:
        text = ""
        with pdfplumber.open(file_path) as pdf:
            for page in pdf.pages:
                text += (page.extract_text() or "") + "\n"
                if len(text) > 8000: break # 限制字数防止 AI 罢工
        return text.strip()
    except Exception as e:
        print(f"!!! 解析 PDF 报错: {e}", flush=True)
        return ""


def save_to_mysql(user_id, url, title, content):
    try:
        conn = pymysql.connect(**DB_CONFIG)
        with conn.cursor() as cursor:
            sql = "INSERT INTO article_archive (user_id, original_url, title, raw_content) VALUES (%s, %s, %s, %s)"
            cursor.execute(sql, (user_id, url, title, content))
        conn.commit()
        return cursor.lastrowid
    except Exception as e:
        print(f"!!! 入库失败: {e}", flush=True)
        return None
    finally:
        if 'conn' in locals(): conn.close()

def search_url_by_title(title_keyword):
    """根据关键词模糊搜索文章标题（优化版）"""
    try:
        # 只取前20个字符进行搜索，避免长字符串模糊查询超时
        short_keyword = title_keyword[:20] 
        print(f">>> 实际进入 SQL 查询的关键词: {short_keyword}", flush=True)
        
        conn = pymysql.connect(**DB_CONFIG)
        with conn.cursor() as cursor:
            # 搜索 title 包含关键字的记录
            sql = "SELECT title, original_url FROM article_archive WHERE title LIKE %s ORDER BY id DESC LIMIT 1"
            cursor.execute(sql, (f"%{short_keyword}%",))
            res = cursor.fetchone()
            print(f">>> SQL 查询结果: {res}", flush=True) # 打印结果到日志
            return res
    except Exception as e:
        print(f"!!! 数据库查询异常: {e}", flush=True)
        return None
    finally:
        if 'conn' in locals(): conn.close()

def get_platform_from_url(url):
    """根据 URL 自动识别平台名称"""
    if 'csdn.net' in url: return 'csdn'
    if 'zhihu.com' in url: return 'zhihu'
    if 'juejin.cn' in url: return 'juejin'
    if 'mp.weixin.qq.com' in url: return 'weixin'  # 新增微信识别
    return 'default'

def save_cookie_to_db(platform, cookie_value):
    """保存或更新平台的 Cookie，带有自动建表防呆设计"""
    try:
        conn = pymysql.connect(**DB_CONFIG)
        with conn.cursor() as cursor:
            # 贴心设计：如果表不存在，自动创建一个
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS platform_cookies (
                    platform VARCHAR(50) PRIMARY KEY,
                    cookie_value TEXT,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
                )
            """)
            # 核心：插入数据，如果平台已存在则更新（UPSERT 逻辑）
            sql = """
                INSERT INTO platform_cookies (platform, cookie_value) 
                VALUES (%s, %s) 
                ON DUPLICATE KEY UPDATE cookie_value = VALUES(cookie_value)
            """
            cursor.execute(sql, (platform, cookie_value))
        conn.commit()
        return True
    except Exception as e:
        print(f"!!! 保存 Cookie 失败: {e}", flush=True)
        return False
    finally:
        if 'conn' in locals(): conn.close()

def get_cookie_from_db(platform):
    """从数据库读取对应平台的 Cookie"""
    try:
        conn = pymysql.connect(**DB_CONFIG)
        with conn.cursor() as cursor:
            cursor.execute("SELECT cookie_value FROM platform_cookies WHERE platform = %s", (platform,))
            result = cursor.fetchone()
            return result[0] if result else ""
    except Exception:
        return ""
    finally:
        if 'conn' in locals(): conn.close()

def update_summary_to_mysql(article_id, summary):
    try:
        conn = pymysql.connect(**DB_CONFIG)
        with conn.cursor() as cursor:
            sql = "UPDATE article_archive SET purified_summary = %s, status = 2 WHERE id = %s"
            cursor.execute(sql, (summary, article_id))
        conn.commit()
    finally:
        if 'conn' in locals(): conn.close()

def call_glm5_summarizer(content):
    client = OpenAI(
        api_key="sk-fqombtgtggssipbqqbxaavpbhvoramruorozecapzxxtnexv",
        base_url="https://api.siliconflow.cn/v1"
    )
    prompt = f"""你是一个高效、无情的“知识粉碎与提纯机”。你的唯一目标是打破用户的信息焦虑，将冗长的网页文章进行“降维打击”，只榨取最纯粹的干货。
    请严格按照以下 Markdown 格式输出，不要多余废话：
    🎯 **核心观点**
    1. 
    2. 
    3. 
    🚀 **行动建议**
    - 
    原文如下：
    {content}"""
    try:
        response = client.chat.completions.create(
            model="Pro/zai-org/GLM-5.1",
            messages=[{"role": "user", "content": prompt}],
            max_tokens=800
        )
        return response.choices[0].message.content
    except Exception as e:
        return f"AI 提纯异常: {e}"

def send_wechat_message(user_id, markdown_content):
    """利用接口凭证，向指定用户主动推送 Markdown 消息"""
    # 1. 获取 Token
    token_url = f"https://qyapi.weixin.qq.com/cgi-bin/gettoken?corpid={CORP_ID}&corpsecret={CORP_SECRET}"
    token_res = requests.get(token_url).json()
    access_token = token_res.get("access_token")
    
    if not access_token:
        print(f"!!! 获取Token失败: {token_res}", flush=True)
        return

    # 2. 推送消息
    send_url = f"https://qyapi.weixin.qq.com/cgi-bin/message/send?access_token={access_token}"
    payload = {
        "touser": user_id,
        "msgtype": "markdown",
        "agentid": AGENT_ID,
        "markdown": {
            "content": markdown_content
        }
    }
    
    # 打印主动推送的返回结果，方便排障
    push_res = requests.post(send_url, data=json.dumps(payload)).json()
    print(f">>> 企微主动推送结果: {push_res}", flush=True)


# --- 核心改造：子线程包揽抓取、存库、提纯、推送的所有脏活 ---
def async_process_article(url, user_id):
    print(f"\n--- [子线程启动] 正在后台处理 URL: {url} ---", flush=True)
    
    # 1. 抓取网页
    title, article_text = get_article_content(url)
    if not title:
        send_wechat_message(user_id, f"❌ **抓取失败**\n链接 `{url}` 可能存在极强的防爬限制或需登录验证。")
        return

    # 2. 存入数据库
    article_id = save_to_mysql(user_id, url, title, article_text)
    if not article_id:
        send_wechat_message(user_id, f"❌ **落盘失败**\n《{title}》抓取成功，但写入 MySQL 异常。")
        return

    # 3. GLM-5.1 提纯
    print(f">>> 开始 AI 提纯 ID:{article_id} 《{title}》", flush=True)
    summary = call_glm5_summarizer(article_text)
    
    # 4. 更新数据库状态
    update_summary_to_mysql(article_id, summary)
    
    # 5. 主动推送到手机
    push_text = f"🔔 **知识提纯完毕**：《{title}》\n\n{summary}"
    send_wechat_message(user_id, push_text)
    print(f"--- [子线程结束] ID:{article_id} 处理并推送完成 ---", flush=True)


@app.route('/wecom', methods=['GET', 'POST'])
def wecom():
    signature = request.args.get('msg_signature')
    timestamp = request.args.get('timestamp')
    nonce = request.args.get('nonce')

    if request.method == 'GET':
        echo_str = request.args.get('echostr')
        try:
            return crypto.check_signature(signature, timestamp, nonce, echo_str)
        except InvalidSignatureException:
            return 'invalid signature'

    # --- 🚨 排障核心：监控所有 POST 请求 ---
    print(f"\n[流量监控] 收到 POST 请求，原始数据长度: {len(request.data)}", flush=True)

    try:
        msg_xml = crypto.decrypt_message(request.data, signature, timestamp, nonce)
        # ✅ 修复这里：直接打印 msg_xml 即可
        print(f"[数据审计] 解密后报文预览: \n{msg_xml[:300]}", flush=True)

        msg = parse_message(msg_xml)
        print(f">>> 识别消息类型: {msg.type}", flush=True)

# --- A. 处理事件消息 (首次关注/进入应用) ---
        if msg.type == 'event':
            if msg.event in ['subscribe', 'enter_agent']:
                welcome_text = (
                    "欢迎唤醒 **稍后阅读粉碎机**！🚀\n\n"
                    "我是你对抗信息焦虑的秘密武器。请尽情向我“倒垃圾”，我会为你提炼黄金。\n\n"
                    "🔧 **核心能力：**\n"
                    "🔗 **发链接**：自动穿透风控，提取长文精华。\n"
                    "📄 **发 PDF**：深度阅读，总结核心观点。\n"
                    "🔑 **配钥匙**：回复 `[cookie] 平台名: 你的cookie` 更新专享门禁卡。\n"
                    "🌅 **收晨报**：每日 8:00，昨日精华自动汇编送达。\n\n"
                    "现在，丢个“吃灰”很久的链接过来试试？"
                )
                reply = create_reply(welcome_text, message=msg)
                return crypto.encrypt_message(reply.render(), nonce, timestamp)

        # --- B. 处理文件消息 (PDF) ---
        elif msg.type == 'file':
            # 1. 安全获取文件名
            file_name = getattr(msg, 'file_name', '未知文件')
            
            if file_name.lower().endswith('.pdf'):
                print(f"\n[收到PDF文件]: {file_name}", flush=True)
                
                # 2. 封装重负载任务（下载、解析、大模型提纯）
                def process_pdf_task(f_id, f_name, u_id):
                    try:
                        # 此处为耗时操作
                        path = download_wecom_file(f_id)
                        raw_text = extract_pdf_text(path)
                        
                        if raw_text:
                            summary = call_glm5_summarizer(raw_text)
                            save_to_mysql(u_id, f"FileId:{f_id}", f_name, raw_text)
                            # 任务完成后，主动向用户推送结果
                            push_text = f"📄 **PDF 提纯完毕**\n《{f_name}》\n\n{summary}"
                            send_wechat_message(u_id, push_text)
                        else:
                            send_wechat_message(u_id, f"❌ 《{f_name}》解析失败：可能是纯图片扫描件。")
                        
                        if os.path.exists(path): os.remove(path)
                    except Exception as e:
                        print(f"[子线程异常] {e}")
                        send_wechat_message(u_id, f"⚠️ 解析过程发生内部错误，请检查服务器日志。")

                # 3. 启动后台子线程（光速脱离，绝不阻塞主进程）
                t = threading.Thread(target=process_pdf_task, args=(msg.media_id, file_name, msg.source))
                t.start()

                # 4. 主线程立刻组装“安抚”消息并 return 回去（解决体验卡顿问题）
                reply_msg = f"📁 **PDF 已捕获**\n\n正在后台开启粉碎机深度解析《{file_name}》...\n\n☕ 体量较大，预计需要 1-2 分钟，完成后将自动推送给您。"
                reply = create_reply(reply_msg, message=msg)
                
                # 光速返回 HTTP 200，让企微知道我们收到了
                return crypto.encrypt_message(reply.render(), nonce, timestamp)

        # --- C. 处理文本消息 ---
        elif msg.type == 'text':
            content_text = msg.content.strip()
            print(f"\n[收到有效文本]: 长度 {len(content_text)} 字符", flush=True)

            # --- 🔮 核心改造：拦截管理员隐藏指令 ---
            if content_text.lower().startswith('[cookie]'):
                try:
                    # 解析格式，例如：[cookie] csdn: uuid_tt_dd=10...
                    command_body = content_text[8:].strip() # 去掉开头的 '[cookie]'
                    platform, cookie_val = command_body.split(':', 1)
                    platform = platform.strip().lower()
                    cookie_val = cookie_val.strip()
                    
                    if save_cookie_to_db(platform, cookie_val):
                        reply_text = f"✅ 收到！**{platform.upper()}** 的门禁卡已更新。\n\n您可以继续发送该平台的文章链接了。"
                    else:
                        reply_text = "❌ 门禁卡保存失败，请检查 MySQL 状态。"
                except ValueError:
                    reply_text = "⚠️ 格式错误！请使用标准格式：\n`[cookie] 平台名: 你的cookie`\n\n例如：\n[cookie] csdn: uuid_tt_dd=..."
                
                reply = create_reply(reply_text, message=msg)
                return crypto.encrypt_message(reply.render(), nonce, timestamp)

            # --- 以下是正常的文章解析逻辑 ---
            url = extract_url(content_text)
            if url:
                # 光速开启子线程，把 url 和 user_id 传过去
                t = threading.Thread(target=async_process_article, args=(url, msg.source))
                t.start()
                
                loading_msg = (
                    f"🔗 **链接已接收**\n\n"
                    f"⏳ [████░░░░░░] 正在同步数据流，解析核心内容...\n"
                    f"稍后 GLM-5.1 提纯完毕将主动推送给您 ☕"
                )
                reply = create_reply(loading_msg, message=msg)
                return crypto.encrypt_message(reply.render(), nonce, timestamp)

            # --- 判断特定的关键词指令 ---
            elif content_text == 'Hello':
                reply = create_reply('World', message=msg)
                return crypto.encrypt_message(reply.render(), nonce, timestamp)

            # --- 最后：如果以上都不是，则作为标题关键词进行搜索 ---
            else:
                print(f">>> 用户尝试查询标题: {content_text}", flush=True)
                result = search_url_by_title(content_text)
                
                if result:
                    found_title, found_url = result
                    reply_text = f"🔍 为您找到最接近的文章：\n\n《{found_title}》\n\n🔗 原文链接：\n{found_url}"
                else:
                    reply_text = f"❓ 未能在粉碎机中找到包含“{content_text}”的文章。\n\n提示：请尝试输入更准确的关键词。"
                
                reply = create_reply(reply_text, message=msg)
                return crypto.encrypt_message(reply.render(), nonce, timestamp)

    except Exception as e:
        print(f"[全局异常]: {e}", flush=True)

    return 'success'
if __name__ == '__main__':
    app.run(host='0.0.0.0', port=8080, debug=False)
