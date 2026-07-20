from flask import Flask, request, jsonify
import pymysql
from datetime import datetime, timedelta

app = Flask(__name__)

DB_CONFIG = {
    'host': '127.0.0.1',
    'user': 'root', 
    'password': 'Lyw99wxy.....',
    'database': 'personal_ai_db',
    'charset': 'utf8mb4'
}

# 增加一个简单的鉴权 Token，防止 API 被恶意调用
API_SECRET = "your_custom_secret_token_123"

def verify_token(req):
    return req.headers.get("Authorization") == f"Bearer {API_SECRET}"

# --- 接口 1：用于接收 Coze 提纯后的数据并落盘 ---
@app.route('/api/save_article', methods=['POST'])
def save_article():
    if not verify_token(request): return jsonify({"error": "Unauthorized"}), 401
    
    data = request.json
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
        return jsonify({"status": "success", "msg": "落盘成功"})
    except Exception as e:
        return jsonify({"status": "error", "msg": str(e)}), 500
    finally:
        if 'conn' in locals(): conn.close()

# --- 接口 2：用于 Coze 晨间简报拉取昨日数据 ---
@app.route('/api/get_daily_articles', methods=['GET'])
def get_daily_articles():
    if not verify_token(request): return jsonify({"error": "Unauthorized"}), 401
    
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
        return jsonify({"status": "success", "data": articles})
    except Exception as e:
        return jsonify({"status": "error", "msg": str(e)}), 500
    finally:
        if 'conn' in locals(): conn.close()

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=8080)