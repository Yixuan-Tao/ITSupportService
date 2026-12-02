"""
结构化日志工具模块

提供结构化日志记录能力，支持：
- JSON 格式日志输出
- 日志级别控制
- 请求追踪信息关联
- 多维度日志分类
"""

import json
import sys
from datetime import datetime
from typing import Optional, Dict, Any
from enum import Enum

from .trace import tracer_service


class LogLevel(Enum):
    """日志级别枚举"""
    DEBUG = "DEBUG"
    INFO = "INFO"
    WARNING = "WARNING"
    ERROR = "ERROR"
    CRITICAL = "CRITICAL"


class LogService:
    """
    结构化日志服务
    
    提供统一的日志记录接口，支持：
    - JSON 格式输出
    - 日志级别过滤
    - 请求追踪关联
    - 自定义字段
    """
    
    def __init__(self, service_name: str = "it-support-agent"):
        self.service_name = service_name
        self.min_level = LogLevel.INFO
        self._log_writer = self._default_log_writer
    
    def set_level(self, level: LogLevel):
        """设置日志级别"""
        self.min_level = level
    
    def set_log_writer(self, writer):
        """设置日志写入器"""
        self._log_writer = writer
    
    def _default_log_writer(self, log_entry: Dict[str, Any]):
        """默认日志写入器（输出到 stdout）"""
        print(json.dumps(log_entry, ensure_ascii=False), file=sys.stdout)
    
    def _should_log(self, level: LogLevel) -> bool:
        """判断是否应该记录该级别的日志"""
        levels = [LogLevel.DEBUG, LogLevel.INFO, LogLevel.WARNING, LogLevel.ERROR, LogLevel.CRITICAL]
        return levels.index(level) >= levels.index(self.min_level)
    
    def _create_log_entry(
        self,
        level: LogLevel,
        message: str,
        **kwargs
    ) -> Dict[str, Any]:
        """创建日志条目"""
        trace_context = tracer_service.get_trace_context()
        
        entry = {
            "timestamp": datetime.now().isoformat(),
            "service": self.service_name,
            "level": level.value,
            "message": message,
            "trace_id": trace_context.get("trace_id"),
            "span_id": trace_context.get("span_id"),
        }
        
        entry.update(kwargs)
        return entry
    
    def debug(self, message: str, **kwargs):
        """记录 DEBUG 级别日志"""
        if self._should_log(LogLevel.DEBUG):
            entry = self._create_log_entry(LogLevel.DEBUG, message, **kwargs)
            self._log_writer(entry)
    
    def info(self, message: str, **kwargs):
        """记录 INFO 级别日志"""
        if self._should_log(LogLevel.INFO):
            entry = self._create_log_entry(LogLevel.INFO, message, **kwargs)
            self._log_writer(entry)
    
    def warning(self, message: str, **kwargs):
        """记录 WARNING 级别日志"""
        if self._should_log(LogLevel.WARNING):
            entry = self._create_log_entry(LogLevel.WARNING, message, **kwargs)
            self._log_writer(entry)
    
    def error(self, message: str, **kwargs):
        """记录 ERROR 级别日志"""
        if self._should_log(LogLevel.ERROR):
            entry = self._create_log_entry(LogLevel.ERROR, message, **kwargs)
            self._log_writer(entry)
    
    def critical(self, message: str, **kwargs):
        """记录 CRITICAL 级别日志"""
        if self._should_log(LogLevel.CRITICAL):
            entry = self._create_log_entry(LogLevel.CRITICAL, message, **kwargs)
            self._log_writer(entry)
    
    def log_api_request(
        self,
        endpoint: str,
        method: str,
        status_code: int,
        duration_ms: float,
        **kwargs
    ):
        """记录 API 请求日志"""
        self.info(
            f"API request completed",
            type="api_request",
            endpoint=endpoint,
            method=method,
            status_code=status_code,
            duration_ms=duration_ms,
            **kwargs
        )
    
    def log_llm_call(
        self,
        model: str,
        success: bool,
        duration_ms: float,
        prompt_tokens: int = 0,
        completion_tokens: int = 0,
        **kwargs
    ):
        """记录 LLM 调用日志"""
        level = LogLevel.INFO if success else LogLevel.WARNING
        if self._should_log(level):
            entry = self._create_log_entry(
                level,
                f"LLM call {'success' if success else 'failed'}",
                type="llm_call",
                model=model,
                success=success,
                duration_ms=duration_ms,
                prompt_tokens=prompt_tokens,
                completion_tokens=completion_tokens,
                **kwargs
            )
            self._log_writer(entry)
    
    def log_workflow_node(
        self,
        node_name: str,
        intent: Optional[str],
        duration_ms: float,
        success: bool = True,
        **kwargs
    ):
        """记录工作流节点执行日志"""
        self.info(
            f"Workflow node completed: {node_name}",
            type="workflow_node",
            node_name=node_name,
            intent=intent,
            duration_ms=duration_ms,
            success=success,
            **kwargs
        )
    
    def log_tool_call(
        self,
        tool_name: str,
        arguments: Dict[str, Any],
        success: bool,
        duration_ms: float,
        **kwargs
    ):
        """记录工具调用日志"""
        level = LogLevel.INFO if success else LogLevel.WARNING
        if self._should_log(level):
            entry = self._create_log_entry(
                level,
                f"Tool call {'success' if success else 'failed'}: {tool_name}",
                type="tool_call",
                tool_name=tool_name,
                arguments=arguments,
                success=success,
                duration_ms=duration_ms,
                **kwargs
            )
            self._log_writer(entry)
    
    def log_error(
        self,
        error_type: str,
        component: str,
        message: str,
        **kwargs
    ):
        """记录错误日志"""
        self.error(
            message,
            type="error",
            error_type=error_type,
            component=component,
            **kwargs
        )


logger = LogService()