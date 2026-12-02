#!/usr/bin/env python3
"""
项目验证脚本

用于验证项目核心功能是否正常工作
"""

import sys
import os
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

print("=" * 60)
print("IT Support AI Agent - 项目验证脚本")
print("=" * 60)

# 测试1: 导入验证
print("\n[测试1] 模块导入验证")
try:
    from app.agent.nodes import classify_intent_keyword, INTENT_KEYWORDS
    from app.agent.state import AgentState, TicketInfo
    from app.utils.trace import tracer_service
    from app.utils.metrics import metrics_service
    from app.utils.logger import logger
    print("✓ 所有模块导入成功")
except Exception as e:
    print(f"✗ 模块导入失败: {e}")
    sys.exit(1)

# 测试2: 意图分类测试
print("\n[测试2] 意图分类验证")
test_cases = [
    ("帮我提交工单", "create_ticket"),
    ("转人工", "handoff"),
    ("查询工单状态", "ticket_query"),
    ("电脑坏了", "incident"),
    ("申请开通权限", "service_request"),
    ("如何连接VPN", "faq"),
    ("Hello", "faq"),
]

failed_cases = []
for message, expected in test_cases:
    result = classify_intent_keyword(message)
    status = "✓" if result == expected else "✗"
    if result != expected:
        failed_cases.append((message, expected, result))
    print(f"  {status} '{message}' -> {result} (预期: {expected})")

if failed_cases:
    print(f"\n  ✗ 失败用例: {len(failed_cases)} 个")
else:
    print("  ✓ 所有意图分类测试通过")

# 测试3: 状态类测试
print("\n[测试3] 状态类验证")
try:
    ticket_info = TicketInfo()
    ticket_info.title = "测试工单"
    ticket_info.priority = "Medium"
    print("✓ TicketInfo 创建成功")
    
    state: AgentState = {
        "messages": [{"role": "user", "content": "测试消息"}],
        "intent": "faq",
        "retrieved_docs": [],
        "ticket_info": ticket_info,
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
    print("✓ AgentState 创建成功")
except Exception as e:
    print(f"✗ 状态类测试失败: {e}")

# 测试4: 追踪服务测试
print("\n[测试4] 追踪服务验证")
try:
    tracer_service.initialize("test-agent")
    with tracer_service.start_span("test_span"):
        print("✓ 追踪服务初始化成功")
        print("✓ Span 创建成功")
except Exception as e:
    print(f"✗ 追踪服务测试失败: {e}")

# 测试5: 指标服务测试
print("\n[测试5] 指标服务验证")
try:
    metrics_service.record_api_request("/test", "GET", 200, 0.1)
    metrics_service.record_llm_call("test-model", True, 0.5)
    metrics_service.record_intent_classification("faq", "keyword")
    print("✓ 指标记录成功")
    
    metrics_output = metrics_service.get_metrics()
    print("✓ 指标输出生成成功")
except Exception as e:
    print(f"✗ 指标服务测试失败: {e}")

# 测试6: 日志服务测试
print("\n[测试6] 日志服务验证")
try:
    logger.info("测试日志信息", test_field="test_value")
    logger.debug("测试调试日志")
    print("✓ 日志服务工作正常")
except Exception as e:
    print(f"✗ 日志服务测试失败: {e}")

print("\n" + "=" * 60)
print("验证完成")
print("=" * 60)

if failed_cases:
    print(f"\n⚠️  注意: 有 {len(failed_cases)} 个测试用例失败")
    for msg, expected, actual in failed_cases:
        print(f"  - '{msg}': 预期 {expected}, 实际 {actual}")
    sys.exit(1)
else:
    print("\n✅ 所有验证通过!")
    sys.exit(0)