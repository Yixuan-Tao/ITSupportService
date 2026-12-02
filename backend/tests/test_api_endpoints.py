"""
API 端点测试
"""

import pytest
from unittest.mock import patch, MagicMock
from fastapi.testclient import TestClient
from app.main import app


class TestApiEndpoints:
    """测试 API 端点"""

    def setup_method(self):
        self.client = TestClient(app)

    def test_health_check(self):
        """测试健康检查端点"""
        response = self.client.get("/health")
        
        assert response.status_code == 200
        assert response.json() == {"status": "healthy"}

    def test_root_endpoint(self):
        """测试根端点"""
        response = self.client.get("/")
        
        assert response.status_code == 200
        assert "IT Support AI Agent API" in response.json()["message"]

    def test_metrics_endpoint(self):
        """测试指标端点"""
        response = self.client.get("/metrics")
        
        assert response.status_code == 200
        assert response.content is not None

    def test_metrics_json_endpoint(self):
        """测试 JSON 格式指标端点"""
        response = self.client.get("/metrics/json")
        
        assert response.status_code == 200
        data = response.json()
        assert "timestamp" in data
        assert "counters" in data
        assert "histograms" in data

    @patch('app.routers.chat.agent_workflow')
    def test_chat_send_message(self, mock_workflow):
        """测试发送消息端点"""
        mock_workflow.invoke.return_value = {
            "response": "这是测试回复",
            "intent": "faq",
            "trace_steps": []
        }
        
        response = self.client.post(
            "/api/chat",
            json={"message": "测试消息"}
        )
        
        assert response.status_code == 200
        data = response.json()
        assert "response" in data
        assert data["response"] == "这是测试回复"
        assert "conversation_id" in data

    @patch('app.routers.chat.agent_workflow')
    def test_chat_send_message_with_conversation_id(self, mock_workflow):
        """测试带会话 ID 的消息发送"""
        mock_workflow.invoke.return_value = {
            "response": "带会话的回复",
            "intent": "faq",
            "trace_steps": []
        }
        
        response = self.client.post(
            "/api/chat",
            json={"message": "测试消息", "conversation_id": 123}
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["response"] == "带会话的回复"

    @patch('app.routers.chat.agent_workflow')
    def test_chat_empty_message(self, mock_workflow):
        """测试空消息处理"""
        response = self.client.post(
            "/api/chat",
            json={"message": ""}
        )
        
        assert response.status_code == 422

    @patch('app.routers.chat.agent_workflow')
    def test_chat_no_message(self, mock_workflow):
        """测试缺少消息字段"""
        response = self.client.post(
            "/api/chat",
            json={}
        )
        
        assert response.status_code == 422

    @patch('app.routers.chat.agent_workflow')
    def test_chat_internal_error(self, mock_workflow):
        """测试内部错误处理"""
        mock_workflow.invoke.side_effect = Exception("内部错误")
        
        response = self.client.post(
            "/api/chat",
            json={"message": "测试消息"}
        )
        
        assert response.status_code == 500
        data = response.json()
        assert "error" in data

    def test_docs_endpoint(self):
        """测试 API 文档端点"""
        response = self.client.get("/docs")
        
        assert response.status_code == 200

    def test_redoc_endpoint(self):
        """测试 ReDoc 文档端点"""
        response = self.client.get("/redoc")
        
        assert response.status_code == 200

    @patch('app.routers.chat.agent_workflow')
    def test_chat_response_structure(self, mock_workflow):
        """测试响应结构"""
        mock_workflow.invoke.return_value = {
            "response": "测试回复",
            "intent": "incident",
            "trace_steps": [
                {"step_name": "router", "duration_ms": 100},
                {"step_name": "retrieval", "duration_ms": 200}
            ],
            "retrieved_docs": [{"content": "测试文档", "source": "test.md"}],
            "tool_calls": []
        }
        
        response = self.client.post(
            "/api/chat",
            json={"message": "测试消息"}
        )
        
        assert response.status_code == 200
        data = response.json()
        assert "response" in data
        assert "intent" in data
        assert "conversation_id" in data
        assert "trace" in data
        assert "steps" in data["trace"]