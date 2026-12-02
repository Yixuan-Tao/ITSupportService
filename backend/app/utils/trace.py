"""
分布式追踪工具模块

集成 OpenTelemetry 提供完整的分布式追踪能力：
- 支持 HTTP 请求追踪
- 支持 LLM 调用追踪
- 支持工具调用追踪
- 支持工作流节点追踪
"""

import os
from typing import Optional, Dict, Any
from contextvars import ContextVar

try:
    from opentelemetry import trace
    from opentelemetry.sdk.trace import TracerProvider
    from opentelemetry.sdk.trace.export import (
        BatchSpanProcessor,
        ConsoleSpanExporter,
    )
    from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
    from opentelemetry.instrumentation.httpx import HTTPXClientInstrumentor
    from opentelemetry.instrumentation.sqlalchemy import SQLAlchemyInstrumentor
    from opentelemetry.sdk.resources import Resource
    OTEL_AVAILABLE = True
except ImportError:
    OTEL_AVAILABLE = False


class TracerService:
    """
    分布式追踪服务
    
    提供完整的分布式追踪能力，支持：
    - HTTP 请求追踪
    - LLM 调用追踪
    - 工具调用追踪
    - 工作流节点追踪
    """
    
    def __init__(self):
        self._initialized = False
        self._tracer = None
        self._span_stack = []
        self.current_trace_id = ContextVar("current_trace_id", default=None)
        self.current_span_id = ContextVar("current_span_id", default=None)
    
    def initialize(self, app_name: str = "it-support-agent"):
        if self._initialized:
            return
        
        if OTEL_AVAILABLE:
            resource = Resource(attributes={"service.name": app_name})
            provider = TracerProvider(resource=resource)
            
            console_exporter = ConsoleSpanExporter()
            processor = BatchSpanProcessor(console_exporter)
            provider.add_span_processor(processor)
            
            trace.set_tracer_provider(provider)
            self._tracer = trace.get_tracer(app_name)
            
            print(f"OpenTelemetry tracer initialized for {app_name}")
        else:
            print(f"OpenTelemetry not available, using simple tracer for {app_name}")
        
        self._initialized = True
    
    def get_tracer(self):
        if not self._initialized:
            self.initialize()
        return self._tracer if OTEL_AVAILABLE else self
    
    def start_span(self, name: str, **kwargs):
        if OTEL_AVAILABLE and self._tracer:
            span = self._tracer.start_as_current_span(name, **kwargs)
            self._span_stack.append(span)
            return span
        else:
            return SimpleSpan(name, **kwargs)
    
    def instrument_fastapi(self, app):
        if OTEL_AVAILABLE:
            FastAPIInstrumentor().instrument_app(app)
    
    def instrument_httpx(self):
        if OTEL_AVAILABLE:
            HTTPXClientInstrumentor().instrument()
    
    def instrument_sqlalchemy(self, engine):
        if OTEL_AVAILABLE:
            SQLAlchemyInstrumentor().instrument(engine=engine)
    
    def set_trace_context(self, trace_id: Optional[str], span_id: Optional[str]):
        """设置当前追踪上下文"""
        if trace_id:
            self.current_trace_id.set(trace_id)
        if span_id:
            self.current_span_id.set(span_id)
    
    def get_trace_context(self) -> Dict[str, Optional[str]]:
        """获取当前追踪上下文"""
        return {
            "trace_id": self.current_trace_id.get(),
            "span_id": self.current_span_id.get()
        }
    
    def record_event(self, name: str, attributes: Dict[str, Any] = None):
        """记录事件"""
        if self._span_stack:
            span = self._span_stack[-1]
            if hasattr(span, "add_event"):
                span.add_event(name, attributes or {})


class SimpleSpan:
    """简化版 Span 实现（当 OpenTelemetry 不可用时）"""
    
    def __init__(self, name: str, **kwargs):
        self.name = name
        self.attributes = kwargs
        self.events = []
    
    def __enter__(self):
        print(f"[TRACE] START: {self.name}")
        if self.attributes:
            print(f"[TRACE] ATTRS: {self.attributes}")
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        print(f"[TRACE] END: {self.name}")
        if exc_val:
            print(f"[TRACE] ERROR: {exc_val}")
    
    def set_attribute(self, key: str, value: Any):
        self.attributes[key] = value
    
    def add_event(self, name: str, attributes: Dict[str, Any] = None):
        self.events.append({"name": name, "attributes": attributes})


tracer_service = TracerService()