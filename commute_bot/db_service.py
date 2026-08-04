import sqlite3
from datetime import datetime, timedelta
import logging

# ================= 数据库初始化 =================
def init_db():
    conn = sqlite3.connect('locations.db')
    
    # 1. 坐标解析缓存表 (降低腾讯地图 API 请求频次)
    conn.execute('''CREATE TABLE IF NOT EXISTS location_cache 
                    (name TEXT PRIMARY KEY, lat REAL, lng REAL)''')
    
    # 2. 行程预约任务表 (支持 SRE 定时调度)
    # status 状态机: 'pending' (待执行), 'done' (已完成)
    conn.execute('''CREATE TABLE IF NOT EXISTS schedule_tasks (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    start_point TEXT,
                    end_point TEXT,
                    push_time TEXT,  -- 格式例如: '2026-06-24 08:30'
                    status TEXT DEFAULT 'pending'
                 )''')
                 
    # 3. 【新增】大模型回复 TTL 高速缓存表 (解决 197s 延迟问题)
    conn.execute('''CREATE TABLE IF NOT EXISTS reply_cache (
                    route_key TEXT PRIMARY KEY, 
                    markdown_reply TEXT, 
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                 )''')
                 
    conn.commit()
    conn.close()

# ================= 行程预约调度服务 =================
def add_schedule_task(start_point, end_point, push_time):
    """插入一条新的定时推送任务"""
    conn = sqlite3.connect('locations.db')
    conn.execute("INSERT INTO schedule_tasks (start_point, end_point, push_time) VALUES (?, ?, ?)", 
                 (start_point, end_point, push_time))
    conn.commit()
    conn.close()

# ================= 底层坐标缓存服务 =================
def get_cached_location(name):
    """读取已缓存的地址坐标"""
    conn = sqlite3.connect('locations.db')
    cursor = conn.execute("SELECT lat, lng FROM location_cache WHERE name=?", (name,))
    row = cursor.fetchone()
    conn.close()
    return row  # 返回 (lat, lng) 或 None

def save_location(name, lat, lng):
    """缓存新的地址坐标"""
    conn = sqlite3.connect('locations.db')
    conn.execute("INSERT OR REPLACE INTO location_cache (name, lat, lng) VALUES (?, ?, ?)", 
                 (name, lat, lng))
    conn.commit()
    conn.close()

# ================= 【新增】大模型回复高速缓存服务 =================
def get_cached_reply(start_point, end_point, ttl_minutes=30):
    """
    读取缓存，并校验是否过期 (默认 30 分钟有效期)
    用于拦截同一早高峰路线的高频重复查询，将查询耗时降至毫秒级
    """
    conn = sqlite3.connect('locations.db')
    route_key = f"{start_point}_{end_point}"
    cursor = conn.execute("SELECT markdown_reply, updated_at FROM reply_cache WHERE route_key=?", (route_key,))
    row = cursor.fetchone()
    conn.close()
    
    if row:
        reply, updated_at_str = row
        updated_at = datetime.strptime(updated_at_str, '%Y-%m-%d %H:%M:%S')
        # 校验生命周期：如果当前时间与更新时间的差值小于 ttl_minutes，说明缓存仍然新鲜有效
        if datetime.now() - updated_at < timedelta(minutes=ttl_minutes):
            return reply
            
    return None

def save_cached_reply(start_point, end_point, markdown_reply):
    """
    写入大模型生成的最新排版报告，并刷新时间戳
    """
    conn = sqlite3.connect('locations.db')
    route_key = f"{start_point}_{end_point}"
    updated_at = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    conn.execute("INSERT OR REPLACE INTO reply_cache (route_key, markdown_reply, updated_at) VALUES (?, ?, ?)", 
                 (route_key, markdown_reply, updated_at))
    conn.commit()
    conn.close()