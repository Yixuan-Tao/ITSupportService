"""
LangGraph Agent 工作流定义模块

使用 LangGraph 库定义和构建 Agent 工作流图：
- 创建 StateGraph 图
- 添加各个处理节点
- 定义节点之间的连接关系（包括条件路由）
- 编译生成可执行的工作流
"""

from langgraph.graph import StateGraph, END
from app.agent.state import AgentState, TicketInfo
from app.agent.nodes import (
    router_node, decide_tool_call, retrieval_node, 
    clarification_node, ticket_builder_node, 
    ticket_submit_node, handoff_node, summarization_node
)


def create_workflow():
    """
    创建并配置 Agent 工作流

    工作流图结构：
    
    入口 → router → [条件路由]
                          │
        ┌─────────────────┼─────────────────┬─────────────────┬──────────────┐
        ▼                 ▼                 ▼                 ▼              ▼
    retrieval        ticket_builder      tool_call         handoff    summarization
        │                 │                 │                 │              │
        ▼                 ▼                 ▼                 ▼              ▼
    clarification    ticket_submit     summarization        END           END
        │                 │
        ├─────────────────┤
        ▼                 ▼
    [需要追问?]    summarization
        │                 │
   Yes  │                 ▼
        ▼              END
    (等待用户回复)
       │
       └──→ router (循环回到路由)

    节点说明：
    - router: 意图识别与路由（工作流入口）
    - retrieval: 从知识库检索相关文档（工具调用）
    - clarification: 信息补全（多轮对话追问）
    - ticket_builder: 生成结构化工单
    - ticket_submit: 提交 Jira 工单（工具调用）
    - handoff: 转人工服务
    - summarization: 总结回复生成

    Returns:
        compiled: 编译后的工作流图，可直接调用
    """
    workflow = StateGraph(AgentState)

    workflow.add_node("router", router_node)
    workflow.add_node("retrieval", retrieval_node)
    workflow.add_node("clarification", clarification_node)
    workflow.add_node("ticket_builder", ticket_builder_node)
    workflow.add_node("ticket_submit", ticket_submit_node)
    workflow.add_node("handoff", handoff_node)
    workflow.add_node("summarization", summarization_node)

    workflow.set_entry_point("router")

    workflow.add_conditional_edges(
        "router",
        decide_tool_call,
        {
            "retrieval": "retrieval",
            "ticket_builder": "ticket_builder",
            "tool_call": "summarization",
            "handoff": "handoff",
            "summarization": "summarization"
        }
    )

    workflow.add_edge("retrieval", "clarification")

    def check_clarification(state: AgentState) -> str:
        """检查是否需要进一步追问"""
        if state["needs_clarification"]:
            return "clarification"
        else:
            return "summarization"

    workflow.add_conditional_edges(
        "clarification",
        check_clarification,
        {
            "clarification": END,
            "ticket_builder": "ticket_builder",
            "summarization": "summarization"
        }
    )

    workflow.add_edge("ticket_builder", "ticket_submit")
    workflow.add_edge("ticket_submit", END)
    workflow.add_edge("handoff", END)
    workflow.add_edge("summarization", END)

    return workflow.compile()


agent_workflow = create_workflow()
