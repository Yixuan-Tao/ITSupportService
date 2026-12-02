"""
请求追踪中间件模块

提供 FastAPI 请求级别的追踪和日志记录能力：
- 请求追踪中间件
- 异常处理中间件
- 请求日志记录
"""

import time
import uuid
from typing import Optional
from fastapi import Request, Response
from fastapi.middleware.base import BaseHTTPMiddleware
from starlette.middleware.base import RequestResponseEndpoint

from .trace import tracer_service
from .metrics import metrics_service
from .logger import logger


class RequestTrackingMiddleware(BaseHTTPMiddleware):
    """
    请求追踪中间件
    
    为每个请求添加追踪能力：
    - 生成请求 ID
    - 记录请求开始和结束时间
    - 记录请求指标
    - 关联追踪上下文
    """
    
    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        request_id = str(uuid.uuid4())[:8]
        start_time = time.time()
        
        request.state.request_id = request_id
        
        trace_context = tracer_service.get_trace_context()
        if not trace_context["trace_id"]:
            tracer_service.set_trace_context(request_id, None)
        
        logger.info(
            f"Request started",
            type="request_start",
            request_id=request_id,
            method=request.method,
            endpoint=str(request.url),
            client_ip=request.client.host if request.client else "unknown"
        )
        
        try:
            response = await call_next(request)
            status_code = response.status_code
            success = 200 <= status_code < 400
        except Exception as e:
            duration_ms = (time.time() - start_time) * 1000
            status_code = 500
            success = False
            
            metrics_service.record_api_request(
                endpoint=str(request.url.path),
                method=request.method,
                status_code=status_code,
                duration=duration_ms / 1000
            )
            metrics_service.record_error("request_error", "middleware")
            
            logger.log_error(
                "request_error",
                "middleware",
                str(e),
                request_id=request_id,
                method=request.method,
                endpoint=str(request.url),
                duration_ms=duration_ms
            )
            
            raise
        
        finally:
            duration_ms = (time.time() - start_time) * 1000
            
            metrics_service.record_api_request(
                endpoint=str(request.url.path),
                method=request.method,
                status_code=status_code,
                duration=duration_ms / 1000
            )
            
            logger.log_api_request(
                endpoint=str(request.url.path),
                method=request.method,
                status_code=status_code,
                duration_ms=duration_ms,
                request_id=request_id
            )
        
        response.headers["X-Request-ID"] = request_id
        
        return response


class ExceptionLoggingMiddleware(BaseHTTPMiddleware):
    """
    异常记录中间件
    
    捕获并记录未处理的异常
    """
    
    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        try:
            return await call_next(request)
        except Exception as e:
            request_id = getattr(request.state, "request_id", "unknown")
            
            logger.error(
                f"Uncaught exception: {str(e)}",
                type="uncaught_exception",
                request_id=request_id,
                method=request.method,
                endpoint=str(request.url),
                exception_type=type(e).__name__
            )
            
            metrics_service.record_error("uncaught_exception", "middleware")
            
            raise