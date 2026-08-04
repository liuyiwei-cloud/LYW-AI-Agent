import os
import logging
from flask import Flask, request, jsonify
import requests
from dotenv import load_dotenv
from db_service import get_cached_location, save_location, init_db
from push_service import send_wechat_msg

# ================= 初始化 =================
app = Flask(__name__)
# 确保在程序启动时数据库文件被初始化
init_db()
# 配置日志格式
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
# 加载环境变量
load_dotenv()

TENCENT_KEY = os.getenv("TENCENT_API_KEY")
HEFENG_KEY = os.getenv("HEFENG_API_KEY")

# ================= 底层工具函数 =================

def call_tencent_api(address):
    """底层调用腾讯 API 获取坐标"""
    url = f"https://apis.map.qq.com/ws/geocoder/v1/?address={address}&key={TENCENT_KEY}"
    try:
        res = requests.get(url, timeout=5).json()
        if res.get("status") == 0:
            loc = res["result"]["location"]
            return loc["lat"], loc["lng"]
    except Exception as e:
        logging.error(f"腾讯 API 请求失败: {e}")
    return None, None

def get_location_coordinate(address):
    """带缓存的坐标获取逻辑"""
    cached = get_cached_location(address)
    if cached:
        logging.info(f"命中缓存: {address}")
        return cached[0], cached[1]
    
    lat, lng = call_tencent_api(address)
    if lat and lng:
        save_location(address, lat, lng)
        logging.info(f"已缓存新地址: {address}")
    return lat, lng

def get_raw_driving_data(start_lat, start_lng, end_lat, end_lng):
    """透传腾讯路径规划原始结果"""
    url = f"https://apis.map.qq.com/ws/direction/v1/driving/?from={start_lat},{start_lng}&to={end_lat},{end_lng}&key={TENCENT_KEY}"
    try:
        res = requests.get(url, timeout=5).json()
        return res.get("result", {})
    except Exception as e:
        return {"error": str(e)}   

def get_raw_weather_data(lng, lat):
    """透传和风天气原始结果"""
    lng_str, lat_str = f"{float(lng):.2f}", f"{float(lat):.2f}"
    url = f"https://ma6hf24nya.re.qweatherapi.com/v7/weather/now?location={lng_str},{lat_str}&key={HEFENG_KEY}"
    try:
        res = requests.get(url, timeout=5).json()
        return res.get("now", {})
    except Exception as e:
        return {"error": str(e)}

# ================= 核心聚合路由 =================
# 引入刚才写的函数
from db_service import add_schedule_task

@app.route("/api/competition/add_task", methods=["POST"])
def api_add_task():
    data = request.get_json(silent=True) or {}
    start_point = data.get("start_point")
    end_point = data.get("end_point")
    push_time = data.get("push_time") # 期望大模型传过来的时间字符串，如 '2026-06-24 08:30'

    if not all([start_point, end_point, push_time]):
        return jsonify({"status": "error", "message": "参数不完整"}), 400

    add_schedule_task(start_point, end_point, push_time)
    logging.info(f"成功创建预约任务: {push_time} 从 {start_point} 到 {end_point}")
    
    return jsonify({"status": "success", "message": "预约成功，已加入调度队列"})

@app.route("/api/competition/get_env_data", methods=["POST"])
def get_env_data():
    data = request.get_json(silent=True) or {}
    start_point, end_point = data.get("start_point"), data.get("end_point")

    if not start_point or not end_point:
        return jsonify({"status": "error", "message": "参数缺失"}), 400

    start_lat, start_lng = get_location_coordinate(start_point)
    end_lat, end_lng = get_location_coordinate(end_point)

    if not start_lat or not end_lat:
         return jsonify({"status": "error", "message": "地址解析失败"}), 400

    # 获取全量数据（不加工）
    route_raw = get_raw_driving_data(start_lat, start_lng, end_lat, end_lng)
    weather_raw = get_raw_weather_data(start_lng, start_lat)
    
    # 告警触发逻辑：直接判断原始数据中的 text 字段
    condition = weather_raw.get("text", "")
    if condition in ["中雨", "大雨", "暴雨"]:
        alert_msg = f"注意！监测到{condition}，请查看系统原始数据以获取精细路况。"
        try:
            send_wechat_msg(alert_msg)
        except Exception as e:
            logging.error(f"推送静默失败: {e}")

    # 返回精细化 JSON
    return jsonify({
        "status": "success",
        "route_detail": route_raw,      
        "weather_detail": weather_raw,  
        "start_point": start_point,
        "end_point": end_point
    })
# ================= 新增推送转发接口 =================
@app.route("/api/push_to_wxpusher", methods=["POST"])
def api_push_to_wxpusher():
    """
    Coze 工作流专用接口：
    接收大模型分析生成的 Markdown 报告，并将其推送至 WxPusher
    """
    data = request.get_json(silent=True) or {}
    content = data.get("content")
    
    if not content:
        return jsonify({"status": "error", "message": "推送内容为空"}), 400
    
    # 直接调用你现有的 send_wechat_msg 发送
    success = send_wechat_msg(content)
    
    if success:
        return jsonify({"status": "success", "message": "已成功转发至 WxPusher"})
    else:
        return jsonify({"status": "error", "message": "推送失败"}), 500
# ================= 入口函数 =================
if __name__ == "__main__":
    # 注意：确保这一行是顶格写的，没有任何缩进
    app.run(host="0.0.0.0", port=9090)