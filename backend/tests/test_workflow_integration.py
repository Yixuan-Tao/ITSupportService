"""
工作流集成测试
"""

import pytest
from unittest.mock import patch, MagicMock
from app.agent.workflow import create_workflow
from app.agent.state import AgentState, TicketInfo


class TestWorkflowIntegration:
    """测试工作流集成"""

    @patch('app.agent.nodes.llm_service')
    @patch('app.agent.nodes.tool_service')
    def test_workflow_faq_intent(self, mock_tool_service, mock_llm_service):
        """测试 FAQ 意图工作流"""
        workflow = create_workflow()
        
        mock_llm_service.generate.return_value = "faq"
        mock_tool_service.call_tool.return_value = MagicMock(
            success=True,
            content=[{"content": "知识库内容", "source": "kb.md", "score": 0.85}]
        )
        mock_llm_service.generate.return_value = "这是一个常见问题的回答"
        
        state: AgentState = {
            "messages": [{"role": "user", "content": "如何连接VPN"}],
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
        
        result = workflow.invoke(state)
        
        assert result["intent"] == "faq"
        assert result["response"] is not None
        assert len(result["trace_steps"]) > 0

    @patch('app.agent.nodes.llm_service')
    @patch('app.agent.nodes.tool_service')
    def test_workflow_create_ticket_intent(self, mock_tool_service, mock_llm_service):
        """测试创建工单意图工作流"""
        workflow = create_workflow()
        
        mock_llm_service.generate.return_value = "create_ticket"
        mock_tool_service.call_tool.return_value = MagicMock(
            success=True,
            content={"key": "IT-123"}
        )
        
        state: AgentState = {
            "messages": [{"role": "user", "content": "帮我提交工单"}],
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
        
        result = workflow.invoke(state)
        
        assert result["intent"] == "create_ticket"
        assert result["submitted_ticket_id"] == "IT-123"

    @patch('app.agent.nodes.llm_service')
    def test_workflow_handoff_intent(self, mock_llm_service):
        """测试转人工意图工作流"""
        workflow = create_workflow()
        
        mock_llm_service.generate.return_value = "handoff"
        
        state: AgentState = {
            "messages": [{"role": "user", "content": "转人工客服"}],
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
        
        result = workflow.invoke(state)
        
        assert result["intent"] == "handoff"
        assert result["should_handoff"] is True
        assert "转接人工" in result["response"]

    @patch('app.agent.nodes.llm_service')
    @patch('app.agent.nodes.tool_service')
    def test_workflow_incident_intent(self, mock_tool_service, mock_llm_service):
        """测试故障报修意图工作流"""
        workflow = create_workflow()
        
        mock_llm_service.generate.return_value = "incident"
        mock_tool_service.call_tool.return_value = MagicMock(
            success=True,
            content=[{"content": "故障排查指南", "source": "kb.md", "score": 0.9}]
        )
        
        state: AgentState = {
            "messages": [{"role": "user", "content": "电脑无法开机"}],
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
        
        result = workflow.invoke(state)
        
        assert result["intent"] == "incident"
        assert result["response"] is not None

    @patch('app.agent.nodes.llm_service')
    @patch('app.agent.nodes.tool_service')
    def test_workflow_ticket_query_intent(self, mock_tool_service, mock_llm_service):
        """测试工单查询意图工作流"""
        workflow = create_workflow()
        
        mock_llm_service.generate.return_value = "ticket_query"
        mock_tool_service.call_tool.return_value = MagicMock(
            success=True,
            content={"key": "IT-123", "status": "In Progress"}
        )
        
        state: AgentState = {
            "messages": [{"role": "user", "content": "查询工单 IT-123 的状态"}],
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
        
        result = workflow.invoke(state)
        
        assert result["intent"] == "ticket_query"
        assert result["response"] is not None

    @patch('app.agent.nodes.llm_service')
    def test_workflow_empty_message(self, mock_llm_service):
        """测试空消息处理"""
        workflow = create_workflow()
        
        mock_llm_service.generate.return_value = "faq"
        
        state: AgentState = {
            "messages": [],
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
        
        result = workflow.invoke(state)
        
        assert result["intent"] == "faq"