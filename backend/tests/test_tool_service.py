"""
工具服务单元测试
"""

import pytest
from unittest.mock import patch, MagicMock
from app.services.tool_service import ToolService, ToolCall, ToolResult


class TestToolService:
    """测试工具服务"""

    @patch('app.services.tool_service.vector_store')
    def test_call_tool_search_knowledge_base(self, mock_vector_store):
        """测试调用搜索知识库工具"""
        tool_service = ToolService()
        
        mock_vector_store.search.return_value = [
            {"content": "测试文档内容", "source": "test.md", "score": 0.85}
        ]
        
        tool_call = ToolCall(
            tool_name="search_knowledge_base",
            arguments={"query": "测试查询", "top_k": 3}
        )
        
        result = tool_service.call_tool(tool_call)
        
        assert result.success is True
        assert len(result.content) == 1
        assert result.content[0]["content"] == "测试文档内容"

    @patch('app.services.tool_service.vector_store')
    def test_call_tool_search_knowledge_base_empty(self, mock_vector_store):
        """测试搜索知识库返回空结果"""
        tool_service = ToolService()
        
        mock_vector_store.search.return_value = []
        
        tool_call = ToolCall(
            tool_name="search_knowledge_base",
            arguments={"query": "测试查询"}
        )
        
        result = tool_service.call_tool(tool_call)
        
        assert result.success is True
        assert len(result.content) == 0

    @patch('app.services.tool_service.jira_service')
    def test_call_tool_create_jira_ticket(self, mock_jira_service):
        """测试调用创建 Jira 工单工具"""
        tool_service = ToolService()
        
        mock_jira_service.create_issue.return_value = {
            "key": "IT-123",
            "id": "12345",
            "self": "https://jira.example.com/rest/api/3/issue/12345"
        }
        
        tool_call = ToolCall(
            tool_name="create_jira_ticket",
            arguments={
                "summary": "测试工单",
                "description": "测试描述",
                "issue_type": "Task",
                "priority": "Medium"
            }
        )
        
        result = tool_service.call_tool(tool_call)
        
        assert result.success is True
        assert result.content["key"] == "IT-123"

    @patch('app.services.tool_service.jira_service')
    def test_call_tool_create_jira_ticket_failure(self, mock_jira_service):
        """测试创建 Jira 工单失败"""
        tool_service = ToolService()
        
        mock_jira_service.create_issue.side_effect = Exception("Jira error")
        
        tool_call = ToolCall(
            tool_name="create_jira_ticket",
            arguments={"summary": "测试工单", "description": "测试描述"}
        )
        
        result = tool_service.call_tool(tool_call)
        
        assert result.success is False
        assert "Jira error" in result.error

    @patch('app.services.tool_service.jira_service')
    def test_call_tool_get_jira_ticket(self, mock_jira_service):
        """测试调用获取 Jira 工单工具"""
        tool_service = ToolService()
        
        mock_jira_service.get_issue.return_value = {
            "key": "IT-123",
            "fields": {
                "summary": "测试工单",
                "status": {"name": "In Progress"},
                "priority": {"name": "Medium"}
            }
        }
        
        tool_call = ToolCall(
            tool_name="get_jira_ticket",
            arguments={"issue_key": "IT-123"}
        )
        
        result = tool_service.call_tool(tool_call)
        
        assert result.success is True
        assert result.content["key"] == "IT-123"

    @patch('app.services.tool_service.jira_service')
    def test_call_tool_get_jira_tickets(self, mock_jira_service):
        """测试调用获取多个 Jira 工单工具"""
        tool_service = ToolService()
        
        mock_jira_service.get_issues_by_keys.return_value = [
            {"key": "IT-123", "summary": "工单1", "status": "In Progress"},
            {"key": "IT-124", "summary": "工单2", "status": "Done"}
        ]
        
        tool_call = ToolCall(
            tool_name="get_jira_tickets",
            arguments={"issue_keys": ["IT-123", "IT-124"]}
        )
        
        result = tool_service.call_tool(tool_call)
        
        assert result.success is True
        assert len(result.content) == 2

    def test_call_tool_unknown_tool(self):
        """测试调用未知工具"""
        tool_service = ToolService()
        
        tool_call = ToolCall(
            tool_name="unknown_tool",
            arguments={"param": "value"}
        )
        
        result = tool_service.call_tool(tool_call)
        
        assert result.success is False
        assert "未知工具" in result.error

    def test_get_available_tools(self):
        """测试获取可用工具列表"""
        tool_service = ToolService()
        
        tools = tool_service.get_available_tools()
        
        assert len(tools) > 0
        tool_names = [tool["name"] for tool in tools]
        assert "search_knowledge_base" in tool_names
        assert "create_jira_ticket" in tool_names
        assert "get_jira_ticket" in tool_names