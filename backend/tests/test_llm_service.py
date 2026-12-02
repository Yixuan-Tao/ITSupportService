"""
LLM 服务单元测试
"""

import pytest
import os
from unittest.mock import patch, MagicMock
from app.services.llm import LLMService


class TestLLMService:
    """测试 LLM 服务"""

    @patch.dict(os.environ, {"QWEN_API_KEY": "test-key"})
    @patch('app.services.llm.httpx.AsyncClient')
    def test_generate_success(self, mock_client):
        """测试 LLM 生成成功"""
        llm_service = LLMService()
        
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "choices": [{"message": {"content": "测试回复"}}]
        }
        mock_client.return_value.__aenter__.return_value.post.return_value = mock_response
        
        result = llm_service.generate([{"role": "user", "content": "测试问题"}])
        
        assert result == "测试回复"

    @patch.dict(os.environ, {"QWEN_API_KEY": "test-key"})
    @patch('app.services.llm.httpx.AsyncClient')
    def test_generate_with_system_prompt(self, mock_client):
        """测试带系统提示词的生成"""
        llm_service = LLMService()
        
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "choices": [{"message": {"content": "系统提示词回复"}}]
        }
        mock_client.return_value.__aenter__.return_value.post.return_value = mock_response
        
        result = llm_service.generate(
            [{"role": "user", "content": "测试问题"}],
            system="你是一个助手"
        )
        
        assert result == "系统提示词回复"

    @patch.dict(os.environ, {"QWEN_API_KEY": "test-key"})
    @patch('app.services.llm.httpx.AsyncClient')
    def test_generate_tool_call(self, mock_client):
        """测试工具调用格式生成"""
        llm_service = LLMService()
        
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "choices": [{
                "message": {
                    "tool_calls": [{
                        "function": {
                            "name": "search_knowledge_base",
                            "arguments": "{\"query\": \"test\"}"
                        }
                    }]
                }
            }]
        }
        mock_client.return_value.__aenter__.return_value.post.return_value = mock_response
        
        tools = [{
            "name": "search_knowledge_base",
            "description": "搜索知识库",
            "parameters": {"query": {"type": "string"}}
        }]
        
        result = llm_service.generate(
            [{"role": "user", "content": "测试问题"}],
            tools=tools
        )
        
        assert "search_knowledge_base" in result

    @patch.dict(os.environ, {"QWEN_API_KEY": ""})
    def test_generate_no_api_key(self):
        """测试无 API Key 时的默认响应"""
        llm_service = LLMService()
        
        result = llm_service.generate([{"role": "user", "content": "如何连接VPN"}])
        
        assert "帮助您" in result

    @patch.dict(os.environ, {"QWEN_API_KEY": "test-key"})
    @patch('app.services.llm.httpx.AsyncClient')
    def test_generate_api_error(self, mock_client):
        """测试 API 错误处理"""
        llm_service = LLMService()
        
        mock_response = MagicMock()
        mock_response.status_code = 500
        mock_response.text = "Server Error"
        mock_client.return_value.__aenter__.return_value.post.return_value = mock_response
        
        result = llm_service.generate([{"role": "user", "content": "测试问题"}])
        
        assert result is not None

    @patch.dict(os.environ, {"QWEN_API_KEY": "test-key"})
    @patch('app.services.llm.httpx.AsyncClient')
    def test_generate_network_error(self, mock_client):
        """测试网络错误处理"""
        llm_service = LLMService()
        
        mock_client.return_value.__aenter__.side_effect = Exception("Network error")
        
        result = llm_service.generate([{"role": "user", "content": "测试问题"}])
        
        assert result is not None

    def test_extract_tool_call(self):
        """测试从响应中提取工具调用"""
        llm_service = LLMService()
        
        json_response = '{"tool_name": "test_tool", "arguments": {"param": "value"}}'
        result = llm_service.extract_tool_call(json_response)
        
        assert result["tool_name"] == "test_tool"
        assert result["arguments"]["param"] == "value"

    def test_extract_tool_call_invalid(self):
        """测试无效 JSON 的工具调用提取"""
        llm_service = LLMService()
        
        result = llm_service.extract_tool_call("not a json")
        
        assert result is None