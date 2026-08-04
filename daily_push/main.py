from flask import Flask, request, jsonify
import pymysql
from datetime import datetime, timedelta
import logging
import requests

# ================= 配置日志输出 =================
# 这样配置后，日志会带有时间、级别，并实时打印在屏幕上
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S'
)
# ===============================================

app = Flask(__name__)

DB_CONFIG = {
    'host': '127.0.0.1',
    'user': 'root', 
    'password': 'xxxxxxxxx', # 请替换为你真实的密码
    'database': 'xxxxxxxxxxx',
    'charset': 'utf8mb4'
}

# 增加一个简单的鉴权 Token，防止 API 被恶意调用
API_SECRET = "lyw_api_2026_xyz"

def verify_token(req):
    return req.headers.get("Authorization") == f"Bearer {API_SECRET}"

# --- 接口 1：用于接收 Coze 提纯后的数据并落盘 ---
@app.route('/api/save_article', methods=['POST'])
def save_article():
    logging.info("收到来自 /api/save_article 的请求...")
    
    if not verify_token(request): 
        logging.warning("鉴权失败：未提供正确的 Token")
        return jsonify({"error": "Unauthorized"}), 401
    
    data = request.json
    logging.info(f"解析请求数据成功，准备处理文章: 《{data.get('title', '未知标题')}》")
    
    try:
        conn = pymysql.connect(**DB_CONFIG)
        with conn.cursor() as cursor:
            sql = """INSERT INTO article_archive 
                     (user_id, original_url, title, raw_content, purified_summary, status) 
                     VALUES (%s, %s, %s, %s, %s, 2)"""
            cursor.execute(sql, (
                data.get('user_id', 'coze_bot'), 
                data.get('url'), 
                data.get('title'), 
                data.get('raw_content', ''), 
                data.get('summary')
            ))
        conn.commit()
        logging.info("数据库落盘成功！")
        return jsonify({"status": "success", "msg": "落盘成功"})
    except Exception as e:
        logging.error(f"数据库操作失败: {str(e)}")
        return jsonify({"status": "error", "msg": str(e)}), 500
    finally:
        if 'conn' in locals(): 
            conn.close()
            logging.info("数据库连接已释放。")

# --- 接口 2：用于 Coze 晨间简报拉取昨日数据 ---
@app.route('/api/get_daily_articles', methods=['GET'])
def get_daily_articles():
    logging.info("收到来自 /api/get_daily_articles 的查询请求...")
    
    if not verify_token(request): 
        logging.warning("鉴权失败：未提供正确的 Token")
        return jsonify({"error": "Unauthorized"}), 401
    
    yesterday = datetime.now() - timedelta(days=1)
    try:
        conn = pymysql.connect(**DB_CONFIG)
        with conn.cursor(pymysql.cursors.DictCursor) as cursor: # 返回字典格式
            sql = """SELECT title, original_url, purified_summary 
                     FROM article_archive 
                     WHERE status = 2 AND created_at > %s 
                     ORDER BY created_at DESC"""
            cursor.execute(sql, (yesterday,))
            articles = cursor.fetchall()
            
        logging.info(f"查询成功，共拉取到 {len(articles)} 篇昨日文章。")
        return jsonify({"status": "success", "data": articles})
    except Exception as e:
        logging.error(f"查询失败: {str(e)}")
        return jsonify({"status": "error", "msg": str(e)}), 500
    finally:
        if 'conn' in locals(): 
            conn.close()
# --- 接口 3：用于接收 Coze 实时推送并转发至 WxPusher ---
@app.route('/api/push_to_wxpusher', methods=['POST'])
def push_to_wxpusher():
    logging.info("收到来自 /api/push_to_wxpusher 的请求...")
    
    # 1. 验证 Token (保持和另外两个接口一样的安全规范)
    if not verify_token(request): 
        logging.warning("鉴权失败：未提供正确的 Token")
        return jsonify({"error": "Unauthorized"}), 401
        
    # 2. 获取 Coze 传过来的 Markdown 内容
    data = request.json or {}
    content = data.get("content")
    
    if not content:
        logging.error("推送失败：Coze 传过来的 content 为空")
        return jsonify({"status": "error", "message": "推送内容为空"}), 400
        
    # 3. 组装并发送给 WxPusher
    try:
        wxpusher_url = "https://wxpusher.zjiecode.com/api/send/message"
        payload = {
            "appToken": "AT_G6vhHDtRY0x3RPUmkbleEyOc7VFPhJ28",  # 请替换为真实的 AppToken
            "content": content,
            "summary": "✅ 您的深度解析已完成",
            "contentType": 3, # 3 代表支持 Markdown 语法格式
            "uids": ["UID_FLsWfz2mf4aCDRjCaI4Rgm8GhzEb"]        # 请替换为你接收消息的真实 UID
        }
        
        res = requests.post(wxpusher_url, json=payload).json()
        
        if res.get("code") == 1000:
            logging.info("实时推送 WxPusher 成功！")
            return jsonify({"status": "success", "msg": "推送成功"})
        else:
            logging.error(f"WxPusher 返回失败: {res}")
            return jsonify({"status": "error", "msg": res.get("msg")}), 500
            
    except Exception as e:
        logging.error(f"推送过程发生系统异常: {str(e)}")
        return jsonify({"status": "error", "msg": str(e)}), 500

if __name__ == '__main__':
    logging.info("Flask 服务启动中，监听 0.0.0.0:8080...")
    app.run(host='0.0.0.0', port=8080)