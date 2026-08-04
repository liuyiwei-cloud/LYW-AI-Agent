import sqlite3
import requests
import json
import logging
import os
from datetime import datetime

# 导入你原本写好的微信推送服务
from push_service import send_wechat_msg

# ================= 配置日志 =================
# 定义日志文件绝对路径（放在你当前脚本目录下）
LOG_FILE = '/root/commute_bot/task_runner.log'

# 确保目录存在（防呆设计，如果目录不存在则自动创建）
os.makedirs(os.path.dirname(LOG_FILE), exist_ok=True)

# 配置全局日志格式（双端输出：文件 + 控制台）
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] - %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S',
    handlers=[
        logging.FileHandler(LOG_FILE, encoding='utf-8'),  # 追加写入日志文件
        logging.StreamHandler()                           # 同时输出到终端屏幕
    ]
)
# ==========================================
# ================= 配置区 =================
COZE_API_URL = "https://api.coze.cn/v1/workflow/run"
COZE_API_TOKEN = "pat_mraEngYBFgw0DM91bFm17Y7MwmXftgpJD3KbYLUI5gSqkIToXwQD4sRgEgufUSYX"
COZE_WORKFLOW_ID = "7656627724978913314" 
# ==========================================

def get_coze_workflow_result(start_point, end_point):
    """请求 Coze 工作流 API 获取大模型排版内容"""
    headers = {
        "Authorization": f"Bearer {COZE_API_TOKEN}",
        "Content-Type": "application/json"
    }
    
    # === 修复 1：补齐工作流画布里要求的必填项 input ===
    params_dict = {
        "input": "请帮我查询现在的通勤路况与天气", 
        "start": start_point, 
        "end": end_point
    }
    
    payload = {
        "workflow_id": COZE_WORKFLOW_ID,
        # === 修复 2：去掉 json.dumps()，直接传字典！===
        # 让 requests 库统一在底层做一次序列化即可
        "parameters": params_dict
    }
    
    try:
        response = requests.post(COZE_API_URL, headers=headers, json=payload, timeout=180)
        response.raise_for_status() 
        res_json = response.json()
        
        if res_json.get("code") == 0:
            data_str = res_json.get("data", "")
            try:
                data_dict = json.loads(data_str)
                # 取出 Coze 节点中定义的 output 变量
                return data_dict.get("output", data_str) 
            except json.JSONDecodeError:
                return data_str
        else:
            error_msg = res_json.get("msg", "未知业务错误")
            logging.error(f"Coze API 业务执行拒绝: {error_msg}")
            return f"🚨 **兜底提示**：大模型大脑罢工了 (错误详情: {error_msg})"
            
    except Exception as e:
        logging.error(f"Coze 请求异常: {str(e)}")
        return f"🚨 **兜底提示**：请求 Coze 云端失败 ({str(e)})"

def trigger_api(start_point, end_point):
    """底层的接口触发与 WxPusher 推送器"""
    
    # 1. 地址清洗与标准化拦截
    if "佳宝" in start_point:
        start_point = "上海市闵行区七宝佳宝新村四村"
    elif not start_point.startswith("上海"):
        start_point = "上海市" + start_point.replace("23号楼", "")
        
    if "天天拍车" in end_point:
        end_point = "上海市闵行区合川路天天拍车"
    elif not end_point.startswith("上海"):
        end_point = "上海市" + end_point.replace("总部", "")

    print(f"正在呼叫 Coze 大模型进行数据生成与排版: [{start_point} -> {end_point}]...")
    
    # 2. 获取 Coze 生成的内容
    msg = get_coze_workflow_result(start_point, end_point)
    
    # 3. 推送给 WxPusher
    try:
        send_wechat_msg(msg)
        print(f"成功触发并推送 WxPusher: [{start_point} -> {end_point}]")
    except Exception as e:
        print(f"WxPusher 推送异常: {e}")


def run_tasks():
    """扫描 SQLite 数据库并执行定时任务"""
    now = datetime.now()
    now_str = now.strftime("%Y-%m-%d %H:%M")      
    today_str = now.strftime("%Y-%m-%d")          
    current_time_str = now.strftime("%H:%M")      
    
    conn = sqlite3.connect('/root/commute_bot/locations.db')
    cursor = conn.cursor()
    
    # ================= 轨道一：全时段任意时间预约消费 =================
    cursor.execute("""
        SELECT id, start_point, end_point 
        FROM schedule_tasks 
        WHERE push_time <= ? AND status = 'pending'
    """, (now_str,))
    tasks = cursor.fetchall()
    
    for task in tasks:
        task_id, start_point, end_point = task
        print(f"【定时触发】执行个性化预约任务 {task_id}: {start_point} -> {end_point}")
        trigger_api(start_point, end_point)
        
        # 状态流转
        cursor.execute("UPDATE schedule_tasks SET status = 'done' WHERE id = ?", (task_id,))
        conn.commit()

    # ================= 轨道二：上午通勤智能兜底机制 =================
    DEFAULT_PUSH_TIME = "08:30"
    DEFAULT_START = "上海市闵行区七宝佳宝新村四村"
    DEFAULT_END = "上海市闵行区合川路天天拍车"
    
    if current_time_str == DEFAULT_PUSH_TIME:
        morning_start = f"{today_str} 00:00"
        morning_end = f"{today_str} 12:00"
        
        cursor.execute("""
            SELECT COUNT(*) 
            FROM schedule_tasks 
            WHERE push_time >= ? AND push_time <= ?
        """, (morning_start, morning_end))
        morning_task_count = cursor.fetchone()[0]
        
        if morning_task_count == 0:
            print(f"【兜底触发】今日上午无任何预约，自动推送常规通勤报告")
            trigger_api(DEFAULT_START, DEFAULT_END)
        else:
            print(f"【兜底静默】今日上午已录入 {morning_task_count} 个个性化预约，兜底机制静默。")

    conn.close()
# ================= 程序的真正入口 =================
if __name__ == "__main__":
    logging.info("=== 🚀 DEBUG: 脚本开始执行 ===")
    run_tasks()
    logging.info("=== 🏁 DEBUG: 脚本扫描完毕 ===")