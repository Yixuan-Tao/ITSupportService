"""
Jira 服务单元测试
"""

import pytest
import os
from unittest.mock import patch, MagicMock
from app.services.jira import JiraService


class TestJiraService:
    """测试 Jira 服务"""

    @patch.dict(os.environ, {
        "JIRA_URL": "https://test.atlassian.net",
        "JIRA_API_TOKEN": "test-token",
        "JIRA_EMAIL": "test@example.com"
    })
    def test_create_issue_success(self):
        """测试创建工单成功"""
        jira_service = JiraService()
        
        mock_response = MagicMock()
        mock_response.status_code = 201
        mock_response.json.return_value = {"key": "IT-123", "id": "12345", "self": "https://test.atlassian.net/rest/api/3/issue/12345"}
        
        with patch("httpx.Client.post", return_value=mock_response):
            result = jira_service.create_issue(
                project_key="IT",
                summary="Test Issue",
                description="Test Description"
            )
            
            assert result["key"] == "IT-123"
            assert result["id"] == "12345"

    @patch.dict(os.environ, {
        "JIRA_URL": "https://test.atlassian.net",
        "JIRA_API_TOKEN": "test-token",
        "JIRA_EMAIL": "test@example.com"
    })
    def test_create_issue_failure(self):
        """测试创建工单失败"""
        jira_service = JiraService()
        
        mock_response = MagicMock()
        mock_response.status_code = 400
        mock_response.text = "Bad Request"
        
        with patch("httpx.Client.post", return_value=mock_response):
            with pytest.raises(Exception) as exc_info:
                jira_service.create_issue(
                    project_key="IT",
                    summary="Test Issue",
                    description="Test Description"
                )
            
            assert "Jira API 错误" in str(exc_info.value)

    @patch.dict(os.environ, {
        "JIRA_URL": "",
        "JIRA_API_TOKEN": "",
        "JIRA_EMAIL": ""
    })
    def test_create_issue_missing_config(self):
        """测试缺少配置时的错误处理"""
        jira_service = JiraService()
        
        with pytest.raises(Exception) as exc_info:
            jira_service.create_issue(
                project_key="IT",
                summary="Test Issue",
                description="Test Description"
            )
        
        assert "Jira 配置不完整" in str(exc_info.value)

    @patch.dict(os.environ, {
        "JIRA_URL": "https://test.atlassian.net",
        "JIRA_API_TOKEN": "test-token",
        "JIRA_EMAIL": "test@example.com"
    })
    def test_get_issue_success(self):
        """测试获取工单成功"""
        jira_service = JiraService()
        
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "key": "IT-123",
            "fields": {
                "summary": "Test Issue",
                "status": {"name": "In Progress"},
                "priority": {"name": "Medium"}
            }
        }
        
        with patch("httpx.Client.get", return_value=mock_response):
            result = jira_service.get_issue("IT-123")
            
            assert result["key"] == "IT-123"
            assert result["fields"]["summary"] == "Test Issue"