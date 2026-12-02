"""
Agent 状态定义模块

定义 LangGraph Agent 工作流中使用的状态数据结构：
- TicketInfo: 工单信息数据结构
- ToolCallInfo: 工具调用信息
- TraceStep: 流程跟踪步骤
- AgentState: Agent 完整状态，包含所有工作流所需的信息
"""

from typing import TypedDict, List, Optional, Dict, Any
from dataclasses import dataclass, field
from datetime import datetime


@dataclass
class TicketInfo:
    """
    工单信息数据结构

    用于在 Agent 工作流中存储和传递工单相关的信息。
    这些信息在多轮对话中逐步收集和完善。
    """
    title: str = ""              # 工单标题
    category: str = ""           # 分类（网络/软件/硬件/权限）
    priority: str = ""          # 优先级（low/medium/high）
    description: str = ""        # 工单描述
    device_type: str = ""       # 设备类型（笔记本/台式机/打印机）
    os: str = ""                # 操作系统
    error_message: str = ""     # 错误信息
    urgency: str = ""           # 紧急程度


@dataclass
class ToolCallInfo:
    """
    工具调用信息数据结构
    
    用于存储工具调用相关的信息，包括调用请求和执行结果。
    """
    tool_name: str = ""          # 工具名称
    arguments: Dict[str, Any] = field(default_factory=dict)  # 工具参数
    result: Optional[Dict[str, Any]] = None  # 工具执行结果
    success: bool = False        # 调用是否成功


@dataclass
class TraceStep:
    """
    流程跟踪步骤数据结构
    
    用于记录 Agent 工作流中每个步骤的详细信息。
    """
    step_name: str              # 步骤名称（router/retrieval/clarification/summarization 等）
    timestamp: datetime          # 时间戳
    input_data: Optional[Dict[str, Any]] = None  # 输入数据
    output_data: Optional[Dict[str, Any]] = None  # 输出数据
    description: str = ""      # 描述信息
    duration_ms: float = 0.0        # 耗时（毫秒）
    prompt: Optional[str] = None    # 完整的 prompt（仅在总结步骤中）


class AgentState(TypedDict):
    """
    Agent 工作流状态

    整个工作流中传递的状态对象，包含：
    - 消息历史
    - 意图识别结果
    - 检索到的文档
    - 工单信息
    - 工具调用信息
    - 流程跟踪信息
    - 各种标志位
    """
    messages: List[dict]                    # 对话消息历史 [{"role": "user/assistant/tool", "content": "..."}]
    intent: Optional[str]                  # 识别出的用户意图（faq/incident/service_request/ticket_query/handoff/create_ticket）
    retrieved_docs: List[dict]              # 从知识库检索到的相关文档
    ticket_info: TicketInfo                # 工单信息（在多轮对话中逐步填充）
    needs_clarification: bool              # 是否需要更多信息（补全工单字段）
    clarification_field: Optional[str]       # 需要补全的字段名
    should_handoff: bool                   # 是否应该转人工
    handoff_reason: Optional[str]           # 转人工原因
    should_submit_ticket: bool              # 是否应该提交工单
    submitted_ticket_id: Optional[str]      # 已提交的 Jira 工单 ID
    response: Optional[str]                 # 返回给用户的响应内容
    
    # 工具调用相关字段
    tool_calls: List[ToolCallInfo]          # 工具调用历史记录
    current_tool_call: Optional[ToolCallInfo]  # 当前正在处理的工具调用
    tool_result: Optional[Dict[str, Any]]   # 最近一次工具调用结果
    is_tool_call: bool                      # 当前是否为工具调用状态
    
    # 流程跟踪字段
    trace_steps: List[TraceStep]               # 流程跟踪步骤列表
    original_query: Optional[str]            # 原始用户问题
    requery_result: Optional[str]            # 重查询结果（如果有）
    context_reconstruction: Optional[str]       # 上下文重组内容
    summarization_prompt: Optional[str]        # 总结步骤的完整 prompt