"""
IT Support AI Agent - FastAPI 应用入口

该模块是整个后端服务的入口点，负责：
- 初始化 FastAPI 应用
- 配置 CORS 中间件
- 注册路由
- 启动时初始化数据库
- 集成分布式追踪和监控指标
- 集成请求追踪中间件
"""

import sys
from pathlib import Path
from contextlib import asynccontextmanager

sys.path.insert(0, str(Path(__file__).parent.parent))

from fastapi import FastAPI, Response
from fastapi.middleware.cors import CORSMiddleware
from app.models.database import init_db
from app.routers import chat
from app.utils.trace import tracer_service
from app.utils.metrics import metrics_service
from app.utils.logger import logger
from app.utils.middleware import RequestTrackingMiddleware, ExceptionLoggingMiddleware


@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期管理"""
    logger.info("Starting IT Support AI Agent...")
    
    tracer_service.initialize("it-support-agent")
    tracer_service.instrument_httpx()
    
    init_db()
    
    logger.info("IT Support AI Agent started successfully")
    yield
    logger.info("IT Support AI Agent shutting down")


app = FastAPI(
    title="IT Support AI Agent",
    description="企业内部 IT 支持 AI Agent API 文档。提供知识问答、意图识别、工单生成和 Jira 集成能力。",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://frontend:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.add_middleware(RequestTrackingMiddleware)
app.add_middleware(ExceptionLoggingMiddleware)


@app.get("/metrics")
async def get_metrics():
    """获取 Prometheus 监控指标"""
    metrics = metrics_service.get_metrics()
    return Response(content=metrics, media_type="text/plain")


@app.get("/metrics/json")
async def get_metrics_json():
    """获取 JSON 格式的监控指标（用于 API 返回）"""
    return metrics_service.get_metrics_json()


app.include_router(chat.router, prefix="/api")


@app.get("/health")
async def health_check():
    return {"status": "healthy"}


@app.get("/")
async def root():
    return {"message": "IT Support AI Agent API"}