"""
pytest 配置文件

配置全局测试设置和 fixtures
"""

import sys
import os
from pathlib import Path
import pytest

sys.path.insert(0, str(Path(__file__).parent.parent))

os.environ["QDRANT_HOST"] = "localhost"
os.environ["QDRANT_PORT"] = "6333"
os.environ["QWEN_API_KEY"] = "test-key"


@pytest.fixture(autouse=True)
def mock_env_variables():
    """设置测试环境变量"""
    original_env = os.environ.copy()
    os.environ["QDRANT_HOST"] = "localhost"
    os.environ["QDRANT_PORT"] = "6333"
    os.environ["QWEN_API_KEY"] = "test-key"
    os.environ["JIRA_URL"] = "https://test.atlassian.net"
    os.environ["JIRA_API_TOKEN"] = "test-token"
    os.environ["JIRA_EMAIL"] = "test@example.com"
    yield
    os.environ.clear()
    os.environ.update(original_env)


@pytest.fixture
def sample_agent_state():
    """创建示例 AgentState"""
    from app.agent.state import AgentState, TicketInfo
    
    return {
        "messages": [{"role": "user", "content": "测试消息"}],
        "intent": None,
        "retrieved_docs": [],
        "ticket_info": TicketInfo(),
        "needs_clarification": False,
        "clarification_field": None,
        "should_handoff": False,
        "handoff_reason": None,
        "should_submit_ticket": False,
        "submitted_ticket_id": None,
        "response": None,
        "tool_calls": [],
        "current_tool_call": None,
        "tool_result": None,
        "is_tool_call": False,
        "trace_steps": [],
        "original_query": None,
        "requery_result": None,
        "context_reconstruction": None,
        "summarization_prompt": None,
    }


@pytest.fixture
def sample_ticket_info():
    """创建示例 TicketInfo"""
    from app.agent.state import TicketInfo
    
    return TicketInfo(
        title="测试工单",
        description="测试描述",
        priority="Medium",
        device_type="笔记本电脑",
        os="Windows 11",
        error_message="测试错误",
        urgency="中"
    )