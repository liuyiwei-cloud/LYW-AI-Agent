import requests
import logging

logging.basicConfig(level=logging.INFO, format='%(asctime)s [%(levelname)s] %(message)s')

# 填入你刚才拿到的 Token 和 工作流 ID
COZE_API_TOKEN = "pat_xxxxxxxxxxxxxxxxxxxx"
WORKFLOW_ID = "xxxxxxxxxxxxxxxxx"

def trigger_coze_workflow():
    url = "https://api.coze.cn/v1/workflow/run"
    headers = {
        "Authorization": f"Bearer {COZE_API_TOKEN}",
        "Content-Type": "application/json"
    }
    payload = {
        "workflow_id": WORKFLOW_ID,
        "parameters": {}  # 你的工作流目前不需要外部输入，传空字典即可
    }
    
    logging.info(f"正在向 Coze 发起定时调用，唤醒工作流: {WORKFLOW_ID}...")
    
    try:
        response = requests.post(url, headers=headers, json=payload)
        res_data = response.json()
        
        if res_data.get("code") == 0:
            logging.info("✅ 工作流触发成功！晨报流水线已启动。")
        else:
            logging.error(f"❌ 触发失败，Coze 返回错误: {res_data}")
    except Exception as e:
        logging.error(f"❌ 请求发生网络异常: {str(e)}")

if __name__ == "__main__":
    trigger_coze_workflow()