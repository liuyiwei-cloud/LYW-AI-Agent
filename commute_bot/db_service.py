import sqlite3

def init_db():
    conn = sqlite3.connect('locations.db')
    # 原有的缓存表
    conn.execute('''CREATE TABLE IF NOT EXISTS location_cache 
                    (name TEXT PRIMARY KEY, lat REAL, lng REAL)''')
    
    # 【新增】行程预约任务表
    # status 状态机: 'pending' (待执行), 'done' (已完成)
    conn.execute('''CREATE TABLE IF NOT EXISTS schedule_tasks (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    start_point TEXT,
                    end_point TEXT,
                    push_time TEXT,  -- 格式例如: '2026-06-24 08:30'
                    status TEXT DEFAULT 'pending'
                 )''')
    conn.commit()
    conn.close()


# 新增一个插入任务的函数
def add_schedule_task(start_point, end_point, push_time):
    conn = sqlite3.connect('locations.db')
    conn.execute("INSERT INTO schedule_tasks (start_point, end_point, push_time) VALUES (?, ?, ?)", 
                 (start_point, end_point, push_time))
    conn.commit()
    conn.close()

def get_cached_location(name):
    conn = sqlite3.connect('locations.db')
    cursor = conn.execute("SELECT lat, lng FROM location_cache WHERE name=?", (name,))
    row = cursor.fetchone()
    conn.close()
    return row  # 返回 (lat, lng) 或 None

def save_location(name, lat, lng):
    conn = sqlite3.connect('locations.db')
    conn.execute("INSERT OR REPLACE INTO location_cache (name, lat, lng) VALUES (?, ?, ?)", 
                 (name, lat, lng))
    conn.commit()
    conn.close()