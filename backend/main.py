import time
from fastapi import FastAPI, Response, status

app = FastAPI()

# 模拟模型加载状态
MODEL_STATUS = {
    "yolo": False,
    "ocr": False,
    "llm": False
}

@app.get("/health", tags=["Infrastructure"])
async def health_check(response: Response):
    """
    深度健康检查：不仅检查服务是否存活，还检查核心模型是否加载完成
    """
    is_ready = all(MODEL_STATUS.values())
    
    health_data = {
        "status": "ready" if is_ready else "initializing",
        "timestamp": time.time(),
        "components": {
            "api": "up",
            "models": MODEL_STATUS,
            "resource_usage": "monitored"
        }
    }

    if not is_ready:
        # 如果模型没加载完，返回 503，告知容器/Nginx 目前不可用
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
        
    return health_data