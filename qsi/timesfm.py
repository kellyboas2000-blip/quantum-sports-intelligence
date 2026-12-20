"""Optional TimesFM inference via an independently hosted HTTP service.
Keep the large TimesFM runtime off Vercel serverless functions.
"""
import os, requests
def predict_goal_trend(history):
    endpoint=os.getenv("QSI_TIMESFM_URL")
    token=os.getenv("QSI_TIMESFM_TOKEN")
    if not endpoint or not history: return None
    headers={"Authorization":f"Bearer {token}"} if token else {}
    try:
        r=requests.post(endpoint,json={"history":history,"horizon":1},headers=headers,timeout=25); r.raise_for_status()
        data=r.json()
        return data.get("forecast") or data
    except Exception as e:
        print(f"TimesFM endpoint unavailable: {e}")
        return None
