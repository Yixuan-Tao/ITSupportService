"""
Agent 工作流节点定义模块

定义 LangGraph Agent 工作流中的各个处理节点：
- router_node: 意图识别与路由
- retrieval_node: 知识库检索（工具调用）
- tool_call_node: 工具调用执行
- clarification_node: 信息补全（多轮对话）
- ticket_builder_node: 工单生成
- ticket_submit_node: Jira 工单提交（工具调用）
- handoff_node: 人工升级
- summarization_node: 总结回复生成
"""

import json
import time
from typing import List, Dict, Any, Optional, Callable
from functools import wraps
from datetime import datetime
from app.agent.state import AgentState, TicketInfo, ToolCallInfo, TraceStep
from app.services.tool_service import tool_service, ToolCall
from app.services.llm import llm_service
from app.utils.trace import tracer_service
from app.utils.metrics import metrics_service
from app.utils.logger import logger


def trace_step(step_name: str, description: str = ""):
    """
    装饰器：跟踪工作流步骤
    
    集成追踪、日志和指标收集功能。
    
    Args:
        step_name: 步骤名称
        description: 步骤描述
    """
    def decorator(func: Callable):
        @wraps(func)
        async def async_wrapper(state: AgentState, *args, **kwargs):
            start_time = time.time()
            input_data = {
                "intent": state.get("intent"),
                "messages_count": len(state.get("messages", [])),
                "retrieved_docs_count": len(state.get("retrieved_docs", [])),
            }
            
            with tracer_service.start_span(f"workflow.{step_name}"):
                try:
                    result = await func(state, *args, **kwargs)
                    success = True
                except Exception as e:
                    success = False
                    raise
                finally:
                    duration_ms = (time.time() - start_time) * 1000
            
            intent = result.get("intent", state.get("intent"))
            
            metrics_service.record_workflow_node(step_name, success, duration_ms / 1000, intent)
            
            logger.log_workflow_node(step_name, intent, duration_ms, success)
            
            output_data = {
                "intent": result.get("intent"),
                "response": result.get("response", "")[:200] if result.get("response") else None,
                "retrieved_docs_count": len(result.get("retrieved_docs", [])),
            }
            
            trace_step_obj = TraceStep(
                step_name=step_name,
                timestamp=datetime.now(),
                input_data=input_data,
                output_data=output_data,
                description=description,
                duration_ms=duration_ms
            )
            
            if "trace_steps" not in result:
                result["trace_steps"] = []
            result["trace_steps"].append(trace_step_obj)
            
            return result
        
        @wraps(func)
        def sync_wrapper(state: AgentState, *args, **kwargs):
            start_time = time.time()
            input_data = {
                "intent": state.get("intent"),
                "messages_count": len(state.get("messages", [])),
                "retrieved_docs_count": len(state.get("retrieved_docs", [])),
            }
            
            with tracer_service.start_span(f"workflow.{step_name}"):
                try:
                    result = func(state, *args, **kwargs)
                    success = True
                except Exception as e:
                    success = False
                    raise
                finally:
                    duration_ms = (time.time() - start_time) * 1000
            
            intent = result.get("intent", state.get("intent"))
            
            metrics_service.record_workflow_node(step_name, success, duration_ms / 1000, intent)
            
            logger.log_workflow_node(step_name, intent, duration_ms, success)
            
            output_data = {
                "intent": result.get("intent"),
                "response": result.get("response", "")[:200] if result.get("response") else None,
                "retrieved_docs_count": len(result.get("retrieved_docs", [])),
            }
            
            trace_step_obj = TraceStep(
                step_name=step_name,
                timestamp=datetime.now(),
                input_data=input_data,
                output_data=output_data,
                description=description,
                duration_ms=duration_ms
            )
            
            if "trace_steps" not in result:
                result["trace_steps"] = []
            result["trace_steps"].append(trace_step_obj)
            
            return result
        
        import inspect
        if inspect.iscoroutinefunction(func):
            return async_wrapper
        return sync_wrapper
    return decorator


INTENT_KEYWORDS = {
    "faq": ["如何", "怎么", "什么", "请问", "能不能", "可以", "是"],
    "incident": ["无法", "坏了", "故障", "连不上", "打不开", "报错", "错误", "不行"],
    "service_request": ["申请", "需要", "想要", "请帮我", "帮我", "开通", "重置"],
    "ticket_query": ["工单", "ticket", "进度", "状态", "查询"],
    "create_ticket": ["提交工单", "创建工单", "开个工单", "新建工单", "我要提交", "帮我提交工单"],
    "handoff": ["人工", "客服", "投诉", "紧急", "转人工"]
}


CLARIFICATION_FIELDS = ["device_type", "os", "error_message", "urgency"]

INTENT_OPTIONS = ["faq", "incident", "service_request", "ticket_query", "create_ticket", "handoff"]

INTENT_DESCRIPTIONS = {
    "faq": "常见问题咨询，如询问操作方法、功能说明等",
    "incident": "故障报修，如系统崩溃、网络不通、设备损坏等",
    "service_request": "服务申请，如申请开通权限、重置密码、安装软件等",
    "ticket_query": "工单查询，如查询工单状态、进度等",
    "create_ticket": "创建工单，明确要求提交工单",
    "handoff": "转人工，请求转接人工客服"
}


def classify_intent_keyword(user_message: str) -> str:
    """
    基于关键词匹配的意图分类（作为回退机制）
    
    Args:
        user_message: 用户输入的消息
    
    Returns:
        意图类型
    """
    user_lower = user_message.lower()
    
    if any(kw in user_lower for kw in INTENT_KEYWORDS["create_ticket"]):
        intent = "create_ticket"
    elif any(kw in user_lower for kw in INTENT_KEYWORDS["handoff"]):
        intent = "handoff"
    elif any(kw in user_lower for kw in INTENT_KEYWORDS["ticket_query"]):
        intent = "ticket_query"
    elif any(kw in user_lower for kw in INTENT_KEYWORDS["incident"]):
        intent = "incident"
    elif any(kw in user_lower for kw in INTENT_KEYWORDS["service_request"]):
        intent = "service_request"
    elif any(kw in user_lower for kw in INTENT_KEYWORDS["faq"]):
        intent = "faq"
    else:
        intent = "faq"
    
    metrics_service.record_intent_classification(intent, "keyword")
    logger.debug(f"Intent classified via keyword: {intent}", message=user_message[:50])
    
    return intent


async def classify_intent(user_message: str) -> str:
    """
    使用 LLM 进行意图分类
    
    优先使用 LLM 进行语义理解，当 LLM 不可用时回退到关键词匹配。
    
    Args:
        user_message: 用户输入的消息
    
    Returns:
        意图类型：faq/incident/service_request/ticket_query/create_ticket/handoff
    """
    intent_options_str = "\n".join([f"- {intent}: {INTENT_DESCRIPTIONS[intent]}" for intent in INTENT_OPTIONS])
    
    prompt = f"""
    请将以下用户消息分类为指定的意图类型之一：
    
    可用意图类型：
    {intent_options_str}
    
    用户消息：{user_message}
    
    要求：
    1. 仅返回意图类型名称（如：faq、incident）
    2. 如果无法确定，返回 "faq"
    """
    
    start_time = time.time()
    try:
        response = await llm_service.generate([{"role": "user", "content": prompt}])
        duration_ms = (time.time() - start_time) * 1000
        
        response = response.strip()
        
        if response in INTENT_OPTIONS:
            metrics_service.record_intent_classification(response, "llm")
            metrics_service.record_llm_call(llm_service.model, True, duration_ms / 1000)
            logger.log_llm_call(llm_service.model, True, duration_ms)
            logger.info(f"Intent classified via LLM: {response}", message=user_message[:50])
            return response
        
        logger.warning(f"LLM returned invalid intent: {response}, falling back to keyword")
    except Exception as e:
        duration_ms = (time.time() - start_time) * 1000
        metrics_service.record_error("llm_error", "intent_classification")
        logger.log_error("llm_error", "intent_classification", str(e))
    
    return classify_intent_keyword(user_message)


@trace_step("router", "分析用户问题，识别用户意图")
async def router_node(state: AgentState) -> AgentState:
    """
    路由节点
    
    工作流入口节点，负责：
    1. 从消息历史中获取最新用户消息
    2. 调用 classify_intent 进行意图分类（使用 LLM）
    3. 将分类结果存入状态
    
    Args:
        state: 当前 Agent 状态
    
    Returns:
        更新后的 Agent 状态
    """
    last_message = state["messages"][-1]["content"] if state["messages"] else ""
    
    if "original_query" not in state or not state["original_query"]:
        state["original_query"] = last_message
    
    intent = await classify_intent(last_message)
    state["intent"] = intent
    
    return state


def decide_tool_call(state: AgentState) -> str:
    """
    决策节点：判断是否需要调用工具
    
    根据意图决定下一步执行路径：
    - faq/incident: 需要检索知识库 -> retrieval
    - create_ticket: 需要创建工单 -> ticket_builder
    - ticket_query: 需要查询工单状态 -> tool_call
    - handoff: 直接转人工 -> handoff
    - 其他: 直接总结回复 -> summarization
    
    Args:
        state: 当前 Agent 状态
    
    Returns:
        下一个节点名称
    """
    intent = state.get("intent", "")
    
    if intent in ["faq", "incident"]:
        return "retrieval"
    elif intent == "create_ticket":
        return "ticket_builder"
    elif intent == "ticket_query":
        return "tool_call"
    elif intent == "handoff":
        return "handoff"
    else:
        return "summarization"


@trace_step("retrieval", "在知识库中检索相关文档")
async def retrieval_node(state: AgentState) -> AgentState:
    """
    知识检索节点（工具调用方式）
    
    根据用户意图和消息内容，调用知识库检索工具获取相关文档。
    
    Args:
        state: 当前 Agent 状态
    
    Returns:
        更新后的 Agent 状态（包含检索到的文档）
    """
    if state["intent"] not in ["faq", "incident"]:
        return state
    
    last_message = state["messages"][-1]["content"]
    
    tool_call = ToolCall(
        tool_name="search_knowledge_base",
        arguments={"query": last_message, "top_k": 3}
    )
    
    result = await tool_service.call_tool(tool_call)
    
    if result.success:
        state["retrieved_docs"] = result.content
        state["tool_calls"].append(ToolCallInfo(
            tool_name="search_knowledge_base",
            arguments={"query": last_message, "top_k": 3},
            result=result.content,
            success=True
        ))
    else:
        state["retrieved_docs"] = []
        state["tool_calls"].append(ToolCallInfo(
            tool_name="search_knowledge_base",
            arguments={"query": last_message, "top_k": 3},
            result=None,
            success=False
        ))
    
    return state


async def tool_call_node(state: AgentState) -> AgentState:
    """
    通用工具调用节点
    
    根据状态中的工具调用信息执行工具调用。
    
    Args:
        state: 当前 Agent 状态
    
    Returns:
        更新后的 Agent 状态（包含工具调用结果）
    """
    tool_call_info = state.get("current_tool_call")
    
    if not tool_call_info or not tool_call_info.tool_name:
        return state
    
    tool_call = ToolCall(
        tool_name=tool_call_info.tool_name,
        arguments=tool_call_info.arguments
    )
    
    result = await tool_service.call_tool(tool_call)
    
    if result.success:
        state["tool_result"] = result.content
        tool_call_info.result = result.content
        tool_call_info.success = True
    else:
        state["tool_result"] = {"error": result.error}
        tool_call_info.result = {"error": result.error}
        tool_call_info.success = False
    
    state["tool_calls"].append(tool_call_info)
    state["current_tool_call"] = None
    
    return state


CLARIFICATION_CONFIG = {
    "trigger_keywords": ["创建工单", "提交工单", "开个工单", "帮我提交", "我要提交工单"],
    "fields": [
        {"name": "device_type", "label": "设备类型"},
        {"name": "os", "label": "操作系统"},
        {"name": "error_message", "label": "错误信息"},
        {"name": "urgency", "label": "紧急程度"}
    ]
}


def _check_wants_ticket(message: str) -> bool:
    """检查用户是否要求创建工单"""
    return any(kw in message for kw in CLARIFICATION_CONFIG["trigger_keywords"])


def _get_next_clarification_field(ticket_info) -> dict:
    """获取下一个需要追问的字段"""
    for field in CLARIFICATION_CONFIG["fields"]:
        if not getattr(ticket_info, field["name"]):
            return field
    return None


@trace_step("clarification", "检查是否需要收集更多信息")
def clarification_node(state: AgentState) -> AgentState:
    """
    信息补全节点

    对于 Incident（故障报修）类问题，如果用户明确要求创建工单，则需要收集必要信息。

    Args:
        state: 当前 Agent 状态

    Returns:
        更新后的 Agent 状态
    """
    state["needs_clarification"] = False
    state["clarification_field"] = None

    if state["intent"] != "incident":
        return state

    last_message = state["messages"][-1]["content"] if state["messages"] else ""

    if not _check_wants_ticket(last_message):
        return state

    next_field = _get_next_clarification_field(state["ticket_info"])
    if next_field:
        state["needs_clarification"] = True
        state["clarification_field"] = next_field["name"]
        state["response"] = f"为了更好地帮助您创建工单，请问您的{next_field['label']}是什么？"

    return state


def ticket_builder_node(state: AgentState) -> AgentState:
    """
    工单生成节点
    
    当信息补全完成后，将收集到的信息整理成结构化工单。
    
    Args:
        state: 当前 Agent 状态
    
    Returns:
        更新后的 Agent 状态（包含待提交的工单信息和提交标志）
    """
    if state["intent"] == "incident" and not state["needs_clarification"]:
        last_message = state["messages"][-1]["content"]
        state["ticket_info"].title = last_message[:100]
        state["ticket_info"].description = last_message
        state["should_submit_ticket"] = True
    elif state["intent"] == "create_ticket":
        last_message = state["messages"][-1]["content"]
        state["ticket_info"].title = last_message[:100]
        state["ticket_info"].description = last_message
        state["ticket_info"].priority = "Medium"
        state["should_submit_ticket"] = True
    
    return state


async def ticket_submit_node(state: AgentState) -> AgentState:
    """
    Jira 工单提交节点（工具调用方式）
    
    将结构化工单提交到 Jira 系统。
    
    Args:
        state: 当前 Agent 状态
    
    Returns:
        更新后的 Agent 状态（包含 Jira 工单 ID 和响应消息）
    """
    if not state["should_submit_ticket"]:
        return state

    ticket = state["ticket_info"]
    
    tool_call = ToolCall(
        tool_name="create_jira_ticket",
        arguments={
            "summary": ticket.title,
            "description": ticket.description,
            "issue_type": "Task",
            "priority": ticket.priority or "Medium"
        }
    )
    
    result = await tool_service.call_tool(tool_call)
    
    if result.success:
        ticket_id = result.content.get("key", "")
        state["submitted_ticket_id"] = ticket_id
        state["response"] = f"工单已提交！工单号：{ticket_id}"
        
        state["tool_calls"].append(ToolCallInfo(
            tool_name="create_jira_ticket",
            arguments={"summary": ticket.title, "description": ticket.description},
            result=result.content,
            success=True
        ))
    else:
        state["response"] = f"工单提交失败：{result.error}"
        state["tool_calls"].append(ToolCallInfo(
            tool_name="create_jira_ticket",
            arguments={"summary": ticket.title, "description": ticket.description},
            result=None,
            success=False
        ))
    
    state["should_submit_ticket"] = False
    return state


def handoff_node(state: AgentState) -> AgentState:
    """
    人工升级节点
    
    当用户明确请求人工服务时，触发此节点。
    
    Args:
        state: 当前 Agent 状态
    
    Returns:
        更新后的 Agent 状态（包含转人工标志和响应消息）
    """
    if state["intent"] == "handoff":
        state["should_handoff"] = True
        state["handoff_reason"] = "用户请求人工服务"
        state["response"] = "正在为您转接人工客服，请稍候..."
    
    return state


SYSTEM_PROMPT_SUMMARIZE = """
你是一个专业的 IT 支持助手，负责总结对话并给出最终回复。

请根据以下信息总结回复用户：
1. 用户的原始问题
2. 检索到的知识库内容（如果有）
3. 工具调用结果（如果有）

回复要求：
- 使用中文
- 简洁明了
- 如果知识库中有相关信息，请引用原文
- 如果有工具调用结果，请结合结果回答
- 如果需要更多信息才能回答，请礼貌地询问
- 如果问题超出 IT 支持范围，请说明并建议提交工单
- 严格禁止编造信息！如果没有相关知识，请明确说明
- 禁止提供不存在的电话号码、分机号或联系方式
- 禁止提及不存在的人工介入流程或紧急联系渠道
- 只能依据提供的知识库内容进行回答
"""


@trace_step("summarization", "基于检索结果和对话历史生成最终回复")
async def summarization_node(state: AgentState) -> AgentState:
    """
    总结回复节点
    
    根据对话历史、检索到的文档和工具调用结果，生成最终回复。
    
    Args:
        state: 当前 Agent 状态
    
    Returns:
        更新后的 Agent 状态（包含最终回复内容和完整 prompt）
    """
    messages = state["messages"]
    
    context = ""
    if state["retrieved_docs"]:
        docs_content = "\n\n".join([f"【来源：{d.get('source', '')}】\n{d.get('content', '')}" for d in state["retrieved_docs"]])
        context = f"\n\n知识库参考：\n{docs_content}"
    
    if state["tool_result"]:
        context += f"\n\n工具调用结果：\n{str(state['tool_result'])}"
    
    last_user_message = messages[-1]["content"] if messages else ""
    
    user_prompt_content = f"{last_user_message}{context}"
    
    full_prompt = f"""
{SYSTEM_PROMPT_SUMMARIZE}

用户问题：
{last_user_message}

{context}
"""
    
    prompt_messages = [
        {"role": "user", "content": user_prompt_content}
    ]
    
    try:
        response = await llm_service.generate(prompt_messages, system=SYSTEM_PROMPT_SUMMARIZE)
        
        references = []
        if state["retrieved_docs"]:
            for doc in state["retrieved_docs"]:
                if doc.get("score", 0) >= 0.7 and "/seed_data/" not in doc.get("source", ""):
                    references.append(doc.get("source", ""))
        
        if references:
            references_text = "\n\n**参考文档：**\n" + "\n".join([f"{i+1}. {ref}" for i, ref in enumerate(references)])
            response += references_text
        
        state["response"] = response
        state["context_reconstruction"] = context
        state["summarization_prompt"] = full_prompt.strip()
    
    except Exception as e:
        state["response"] = f"生成回复时出错：{str(e)}"
        state["summarization_prompt"] = f"生成回复时出错：{str(e)}"
    
    return state