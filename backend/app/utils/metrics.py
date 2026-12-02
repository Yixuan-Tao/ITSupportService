"""
监控指标工具模块

集成 Prometheus 提供完整的监控指标收集能力：
- API 请求指标
- LLM 调用指标
- 向量检索指标
- 工单创建指标
- 错误计数指标
- 工作流节点指标
"""

import time
import uuid
from collections import defaultdict
from typing import Optional, Dict, Any, List
from datetime import datetime


class MetricsService:
    """
    监控指标服务
    
    提供完整的指标收集能力，支持：
    - 计数器（Counter）
    - 直方图（Histogram）
    - 仪表盘（Gauge）
    """
    
    def __init__(self):
        # 计数器
        self.counters = defaultdict(int)
        # 直方图（存储原始值用于计算）
        self.histograms = defaultdict(list)
        # 仪表盘（瞬时值）
        self.gauges = {}
        # 标签索引（用于维度聚合）
        self.labels = defaultdict(set)
        # 指标描述信息
        self.metric_descriptions = {
            "api_requests_total": "Total API requests",
            "api_request_duration_seconds": "API request duration",
            "llm_calls_total": "Total LLM calls",
            "llm_call_duration_seconds": "LLM call duration",
            "vector_search_total": "Total vector search operations",
            "vector_search_duration_seconds": "Vector search duration",
            "ticket_creation_total": "Total ticket creations",
            "error_count": "Error count",
            "workflow_node_total": "Workflow node executions",
            "workflow_node_duration_seconds": "Workflow node duration",
            "intent_classification_total": "Intent classification count",
            "clarification_count": "Clarification attempts",
        }
    
    def record_api_request(self, endpoint: str, method: str, status_code: int, duration: float):
        """记录 API 请求指标"""
        self.counters[f"api_requests_total{{endpoint=\"{endpoint}\",method=\"{method}\",status=\"{status_code}\"}}"] += 1
        self.histograms[f"api_request_duration_seconds{{endpoint=\"{endpoint}\",method=\"{method}\"}}"].append(duration)
        self.labels["api_endpoints"].add(endpoint)
    
    def record_llm_call(self, model: str, success: bool, duration: float, token_count: int = 0):
        """记录 LLM 调用指标"""
        self.counters[f"llm_calls_total{{model=\"{model}\",success=\"{success}\"}}"] += 1
        self.histograms[f"llm_call_duration_seconds{{model=\"{model}\"}}"].append(duration)
        if token_count > 0:
            self.histograms[f"llm_token_count{{model=\"{model}\"}}"].append(token_count)
        self.labels["llm_models"].add(model)
    
    def record_vector_search(self, success: bool, duration: float, results_count: int = 0):
        """记录向量检索指标"""
        self.counters[f"vector_search_total{{success=\"{success}\"}}"] += 1
        self.histograms[f"vector_search_duration_seconds"].append(duration)
        if results_count > 0:
            self.histograms["vector_search_results_count"].append(results_count)
    
    def record_ticket_creation(self, success: bool, source: str = 'api'):
        """记录工单创建指标"""
        self.counters[f"ticket_creation_total{{success=\"{success}\",source=\"{source}\"}}"] += 1
    
    def record_error(self, error_type: str, component: str, intent: Optional[str] = None):
        """记录错误指标"""
        labels = [f"type=\"{error_type}\"", f"component=\"{component}\""]
        if intent:
            labels.append(f"intent=\"{intent}\"")
        label_str = ",".join(labels)
        self.counters[f"error_count{{{label_str}}}"] += 1
        self.labels["error_types"].add(error_type)
        self.labels["components"].add(component)
    
    def record_workflow_node(self, node_name: str, success: bool, duration: float, intent: Optional[str] = None):
        """记录工作流节点执行指标"""
        labels = [f"node=\"{node_name}\"", f"success=\"{success}\""]
        if intent:
            labels.append(f"intent=\"{intent}\"")
        label_str = ",".join(labels)
        self.counters[f"workflow_node_total{{{label_str}}}"] += 1
        self.histograms[f"workflow_node_duration_seconds{{node=\"{node_name}\"}}"].append(duration)
        self.labels["workflow_nodes"].add(node_name)
    
    def record_intent_classification(self, intent: str, method: str = "keyword"):
        """记录意图分类指标"""
        self.counters[f"intent_classification_total{{intent=\"{intent}\",method=\"{method}\"}}"] += 1
        self.labels["intents"].add(intent)
    
    def record_clarification(self, field: str, completed: bool):
        """记录追问指标"""
        self.counters[f"clarification_count{{field=\"{field}\",completed=\"{completed}\"}}"] += 1
    
    def set_gauge(self, name: str, value: float, labels: Dict[str, str] = None):
        """设置仪表盘指标"""
        label_str = ""
        if labels:
            label_parts = [f"{k}=\"{v}\"" for k, v in labels.items()]
            label_str = "{" + ",".join(label_parts) + "}"
        self.gauges[f"{name}{label_str}"] = value
    
    def _calculate_histogram_stats(self, values: List[float]) -> Dict[str, float]:
        """计算直方图统计信息"""
        if not values:
            return {}
        sorted_values = sorted(values)
        n = len(sorted_values)
        return {
            "count": n,
            "sum": sum(values),
            "avg": sum(values) / n,
            "min": sorted_values[0],
            "max": sorted_values[-1],
            "p50": sorted_values[int(n * 0.5)] if n > 0 else 0,
            "p90": sorted_values[int(n * 0.9)] if n > 0 else 0,
            "p99": sorted_values[int(n * 0.99)] if n > 0 else 0,
        }
    
    def get_metrics(self) -> str:
        """生成 Prometheus 格式的指标输出"""
        lines = []
        
        for metric_name, description in self.metric_descriptions.items():
            lines.append(f"# HELP it_support_{metric_name} {description}")
            lines.append(f"# TYPE it_support_{metric_name} counter")
        
        for key, value in self.counters.items():
            lines.append(f"it_support_{key} {value}")
        
        for key, values in self.histograms.items():
            stats = self._calculate_histogram_stats(values)
            if stats:
                lines.append(f"# HELP it_support_{key}_sum Sum of {key}")
                lines.append(f"# TYPE it_support_{key}_sum gauge")
                lines.append(f"it_support_{key}_sum {stats['sum']}")
                
                lines.append(f"# HELP it_support_{key}_count Count of {key}")
                lines.append(f"# TYPE it_support_{key}_count gauge")
                lines.append(f"it_support_{key}_count {stats['count']}")
                
                lines.append(f"# HELP it_support_{key}_avg Average {key}")
                lines.append(f"# TYPE it_support_{key}_avg gauge")
                lines.append(f"it_support_{key}_avg {stats['avg']:.4f}")
                
                lines.append(f"# HELP it_support_{key}_min Minimum {key}")
                lines.append(f"# TYPE it_support_{key}_min gauge")
                lines.append(f"it_support_{key}_min {stats['min']:.4f}")
                
                lines.append(f"# HELP it_support_{key}_max Maximum {key}")
                lines.append(f"# TYPE it_support_{key}_max gauge")
                lines.append(f"it_support_{key}_max {stats['max']:.4f}")
        
        for key, value in self.gauges.items():
            lines.append(f"# HELP it_support_{key} Gauge metric")
            lines.append(f"# TYPE it_support_{key} gauge")
            lines.append(f"it_support_{key} {value}")
        
        return "\n".join(lines)
    
    def get_metrics_json(self) -> Dict[str, Any]:
        """获取 JSON 格式的指标数据（用于 API 返回）"""
        result = {
            "timestamp": datetime.now().isoformat(),
            "counters": dict(self.counters),
            "histograms": {
                key: self._calculate_histogram_stats(values)
                for key, values in self.histograms.items()
            },
            "gauges": dict(self.gauges),
            "labels": {key: list(values) for key, values in self.labels.items()}
        }
        return result


metrics_service = MetricsService()