"""
信息补全节点单元测试
"""

import pytest
from app.agent.nodes import _check_wants_ticket, _get_next_clarification_field, CLARIFICATION_CONFIG
from app.agent.state import TicketInfo


class TestClarification:
    """测试信息补全功能"""

    def test_check_wants_ticket(self):
        """测试检查用户是否要求创建工单"""
        trigger_keywords = CLARIFICATION_CONFIG["trigger_keywords"]
        
        for keyword in trigger_keywords:
            assert _check_wants_ticket(f"我要{keyword}") is True
        
        non_trigger_messages = [
            "帮我解决问题",
            "怎么连接VPN",
            "网络问题",
            "查询工单"
        ]
        for msg in non_trigger_messages:
            assert _check_wants_ticket(msg) is False

    def test_get_next_clarification_field(self):
        """测试获取下一个需要追问的字段"""
        ticket_info = TicketInfo()
        
        next_field = _get_next_clarification_field(ticket_info)
        assert next_field is not None
        assert next_field["name"] == "device_type"

        ticket_info.device_type = "笔记本电脑"
        next_field = _get_next_clarification_field(ticket_info)
        assert next_field is not None
        assert next_field["name"] == "os"

        ticket_info.os = "Windows 11"
        next_field = _get_next_clarification_field(ticket_info)
        assert next_field is not None
        assert next_field["name"] == "error_message"

        ticket_info.error_message = "蓝屏报错"
        next_field = _get_next_clarification_field(ticket_info)
        assert next_field is not None
        assert next_field["name"] == "urgency"

        ticket_info.urgency = "高"
        next_field = _get_next_clarification_field(ticket_info)
        assert next_field is None

    def test_ticket_info_initial_state(self):
        """测试工单信息初始状态"""
        ticket_info = TicketInfo()
        assert ticket_info.device_type is None
        assert ticket_info.os is None
        assert ticket_info.error_message is None
        assert ticket_info.urgency is None
        assert ticket_info.title is None
        assert ticket_info.description is None
        assert ticket_info.priority is None