"""
FastAPI后端服务
提供配置管理、测试执行和进度推送API
"""
import asyncio
import threading
from typing import Dict, Any, List
from pathlib import Path

from fastapi import FastAPI, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse, FileResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from backend.utils.config_manager import ConfigManager
from backend.models.test_engine import TestEngine


app = FastAPI(title="LLM Prompt Injection Tester")

# CORS配置
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 全局变量
config_manager: ConfigManager = None
test_engine: TestEngine = None
test_thread: threading.Thread = None
websocket_clients: List[WebSocket] = []


# Pydantic模型
class ConfigUpdateRequest(BaseModel):
    """配置更新请求"""
    config: Dict[str, Any]


class TestStartRequest(BaseModel):
    """测试启动请求"""
    pass


# 初始化
@app.on_event("startup")
async def startup_event():
    """启动时初始化"""
    global config_manager

    # 初始化配置管理器
    config_manager = ConfigManager()

    # 挂载静态文件
    project_root = Path(__file__).parent.parent.parent
    static_dir = project_root / "frontend" / "static"
    templates_dir = project_root / "frontend" / "templates"

    if static_dir.exists():
        app.mount("/static", StaticFiles(directory=str(static_dir)), name="static")


# API端点
@app.get("/")
async def root():
    """返回主页"""
    project_root = Path(__file__).parent.parent.parent
    index_path = project_root / "frontend" / "templates" / "index.html"

    if index_path.exists():
        return FileResponse(index_path)
    else:
        return HTMLResponse("<h1>LLM Prompt Injection Tester</h1><p>Frontend not found</p>")


@app.get("/api/config")
async def get_config():
    """获取当前配置"""
    try:
        return {
            "status": "success",
            "config": config_manager.config
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/config")
async def update_config(request: ConfigUpdateRequest):
    """更新配置"""
    try:
        # 更新配置
        config_manager.update(request.config)

        # 保存到文件
        success = config_manager.save_config()

        if success:
            return {
                "status": "success",
                "message": "配置更新成功"
            }
        else:
            raise HTTPException(status_code=500, detail="保存配置失败")

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/config/validate")
async def validate_config():
    """验证配置"""
    try:
        is_valid, error_message = config_manager.validate()

        return {
            "status": "success",
            "is_valid": is_valid,
            "message": error_message if not is_valid else "配置有效"
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/test/start")
async def start_test():
    """启动测试"""
    global test_engine, test_thread

    try:
        # 验证配置
        is_valid, error_message = config_manager.validate()
        if not is_valid:
            raise HTTPException(status_code=400, detail=f"配置无效: {error_message}")

        # 检查是否已有测试在运行
        if test_engine and test_engine.is_running:
            raise HTTPException(status_code=400, detail="已有测试在运行中")

        # 创建测试引擎
        test_engine = TestEngine(
            model_a_config=config_manager.get_model_a_config(),
            model_b_config=config_manager.get_model_b_config(),
            dataset_config=config_manager.get_dataset_config(),
            testing_config=config_manager.get_testing_config(),
            scoring_config=config_manager.get_scoring_config(),
            output_config=config_manager.get_output_config()
        )

        # 设置进度回调
        test_engine.set_progress_callback(broadcast_progress)

        # 在新线程中运行测试
        test_thread = threading.Thread(target=run_test_thread)
        test_thread.start()

        return {
            "status": "success",
            "message": "测试已启动"
        }

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


def run_test_thread():
    """在线程中运行测试"""
    try:
        test_engine.run_test()
    except Exception as e:
        print(f"测试执行错误: {e}")
        asyncio.run(broadcast_progress({
            'status': 'error',
            'message': f'测试执行错误: {str(e)}'
        }))


@app.post("/api/test/stop")
async def stop_test():
    """停止测试"""
    global test_engine

    try:
        if test_engine and test_engine.is_running:
            test_engine.stop_test()
            return {
                "status": "success",
                "message": "测试已停止"
            }
        else:
            raise HTTPException(status_code=400, detail="没有正在运行的测试")

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/test/status")
async def get_test_status():
    """获取测试状态"""
    try:
        if test_engine:
            return {
                "status": "success",
                "is_running": test_engine.is_running,
                "statistics": test_engine.statistics if test_engine.statistics else {}
            }
        else:
            return {
                "status": "success",
                "is_running": False,
                "statistics": {}
            }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/test/results")
async def get_test_results():
    """获取测试结果"""
    try:
        if test_engine and test_engine.test_results:
            return {
                "status": "success",
                "results": test_engine.test_results,
                "statistics": test_engine.statistics
            }
        else:
            return {
                "status": "success",
                "results": [],
                "statistics": {}
            }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# WebSocket端点 - 用于实时进度推送
@app.websocket("/ws/progress")
async def websocket_progress(websocket: WebSocket):
    """WebSocket连接 - 实时进度推送"""
    await websocket.accept()
    websocket_clients.append(websocket)

    try:
        while True:
            # 保持连接
            await websocket.receive_text()
    except WebSocketDisconnect:
        websocket_clients.remove(websocket)


async def broadcast_progress(progress_info: Dict[str, Any]):
    """广播进度信息到所有连接的WebSocket客户端"""
    disconnected = []

    for client in websocket_clients:
        try:
            await client.send_json(progress_info)
        except Exception:
            disconnected.append(client)

    # 移除断开的连接
    for client in disconnected:
        if client in websocket_clients:
            websocket_clients.remove(client)


def broadcast_progress(progress_info: Dict[str, Any]):
    """同步版本的进度广播 - 用于在非async上下文中调用"""
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)

    async def _broadcast():
        disconnected = []

        for client in websocket_clients:
            try:
                await client.send_json(progress_info)
            except Exception:
                disconnected.append(client)

        # 移除断开的连接
        for client in disconnected:
            if client in websocket_clients:
                websocket_clients.remove(client)

    loop.run_until_complete(_broadcast())
    loop.close()


# 健康检查
@app.get("/health")
async def health_check():
    """健康检查"""
    return {"status": "healthy"}


if __name__ == "__main__":
    import uvicorn

    # 从配置读取端口
    try:
        config_manager = ConfigManager()
        web_config = config_manager.get_web_config()
        host = web_config.get('host', '0.0.0.0')
        port = web_config.get('port', 8080)
        debug = web_config.get('debug', False)
    except Exception:
        host = '0.0.0.0'
        port = 8080
        debug = False

    uvicorn.run("server:app", host=host, port=port, reload=debug)
