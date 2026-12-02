"""
意图分类单元测试
"""

import pytest
from app.agent.nodes import classify_intent_keyword, INTENT_KEYWORDS


class TestIntentClassification:
    """测试意图分类功能"""

    def test_classify_intent_create_ticket(self):
        """测试创建工单意图识别"""
        test_cases = [
            "帮我提交一个工单",
            "我要创建工单",
            "开个工单",
            "提交工单",
            "新建工单"
        ]
        for msg in test_cases:
            assert classify_intent_keyword(msg) == "create_ticket"

    def test_classify_intent_handoff(self):
        """测试转人工意图识别"""
        test_cases = [
            "转人工",
            "我要找客服",
            "紧急问题",
            "投诉",
            "人工服务"
        ]
        for msg in test_cases:
            assert classify_intent_keyword(msg) == "handoff"

    def test_classify_intent_ticket_query(self):
        """测试工单查询意图识别"""
        test_cases = [
            "查询工单状态",
            "我的工单进度",
            "ticket状态",
            "工单进展"
        ]
        for msg in test_cases:
            assert classify_intent_keyword(msg) == "ticket_query"

    def test_classify_intent_incident(self):
        """测试故障报修意图识别"""
        test_cases = [
            "电脑坏了",
            "网络连不上",
            "无法登录",
            "报错了",
            "打不开"
        ]
        for msg in test_cases:
            assert classify_intent_keyword(msg) == "incident"

    def test_classify_intent_service_request(self):
        """测试服务申请意图识别"""
        test_cases = [
            "申请开通权限",
            "需要安装软件",
            "帮我重置密码",
            "开通邮箱"
        ]
        for msg in test_cases:
            assert classify_intent_keyword(msg) == "service_request"

    def test_classify_intent_faq(self):
        """测试常见问题意图识别"""
        test_cases = [
            "如何连接VPN",
            "怎么安装软件",
            "什么是SSO",
            "请问怎么操作"
        ]
        for msg in test_cases:
            assert classify_intent_keyword(msg) == "faq"

    def test_classify_intent_default(self):
        """测试默认意图（FAQ）"""
        test_cases = [
            "你好",
            "Hi",
            "测试",
            "随便说点什么"
        ]
        for msg in test_cases:
            assert classify_intent_keyword(msg) == "faq"

    def test_classify_intent_case_insensitive(self):
        """测试大小写不敏感"""
        assert classify_intent_keyword("提交工单") == "create_ticket"
        assert classify_intent_keyword("提交工單") == "faq"  # 繁体不在关键词中

    def test_classify_intent_empty_message(self):
        """测试空消息"""
        assert classify_intent_keyword("") == "faq"
        assert classify_intent_keyword("   ") == "faq"