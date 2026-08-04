from flask import Flask, request, jsonify
import sqlite3
import logging

app = Flask(__name__)

@app.route('/api/add_task', methods=['POST'])
def add_task():
    try:
        data = request.json or {}
        start = data.get('start_point') 
        end = data.get('end_point')
        push_time = data.get('push_time') 
        
        if not all([start, end, push_time]):
            return jsonify({"code": 400, "msg": f"参数缺失: start={start}, end={end}, time={push_time}"})
        
        conn = sqlite3.connect('/root/commute_bot/locations.db')
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO schedule_tasks (start_point, end_point, push_time, status) VALUES (?, ?, ?, 'pending')",
            (start, end, push_time)
        )
        conn.commit()
        conn.close()
        return jsonify({"code": 0, "msg": f"成功写入: {push_time}"})
    except Exception as e:
        return jsonify({"code": 500, "msg": f"服务器内部异常: str(e)"})
if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000)