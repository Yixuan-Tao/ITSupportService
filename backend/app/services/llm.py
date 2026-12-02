"""
LLM 服务模块

提供大语言模型调用功能：
- 使用 Qwen API（阿里云 DashScope 服务）
- 支持 Qwen 3.5-122B-A10B 等模型
- 使用 OpenAI 兼容格式
- 支持工具调用（function calling）机制
"""

import os
import json
from typing import List, Optional, Dict, Any
import httpx


class LLMService:
    def __init__(self):
        # 使用 Qwen API（与 Embedding 相同的配置）
        self.base_url = os.getenv("QWEN_API_BASE_URL", "https://dashscope.aliyuncs.com/compatible-mode/v1")
        self.api_key = os.getenv("QWEN_API_KEY", "")
        self.model = os.getenv("QWEN_LLM_MODEL", "qwen3.5-122b-a10b")
        self.max_tokens = 2048
    
    async def generate(
        self,
        messages: List[dict],
        system: Optional[str] = None,
        tools: Optional[List[Dict[str, Any]]] = None
    ) -> str:
        """
        生成 LLM 响应
        
        Args:
            messages: 消息历史列表
            system: 系统提示词
            tools: 可用工具列表（用于工具调用）
        
        Returns:
            LLM 响应文本或工具调用 JSON
        """
        if not self.api_key:
            return self._get_default_response(messages)
        
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }

        payload = {
            "model": self.model,
            "max_tokens": self.max_tokens,
            "messages": messages
        }

        if system:
            system_message = {"role": "system", "content": system}
            payload["messages"] = [system_message] + messages
        
        if tools and len(tools) > 0:
            payload["tools"] = self._format_tools_for_openai(tools)
            payload["tool_choice"] = {"type": "auto"}

        try:
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    f"{self.base_url}/chat/completions",
                    headers=headers,
                    json=payload,
                    timeout=60.0
                )

                if response.status_code != 200:
                    print(f"LLM API error: {response.status_code} - {response.text}")
                    return self._get_default_response(messages)

                data = response.json()
                
                choices = data.get("choices", [])
                if choices:
                    message = choices[0].get("message", {})
                    
                    if "tool_calls" in message:
                        return self._format_tool_call_response(message)
                    
                    content = message.get("content", "")
                    if content:
                        return content
            
            return str(data)
        except Exception as e:
            print(f"LLM API call failed: {str(e)}")
            return self._get_default_response(messages)
    
    def _get_default_response(self, messages: List[dict]) -> str:
        """
        当 LLM API 不可用时返回默认响应
        
        Args:
            messages: 消息历史列表
        
        Returns:
            默认响应文本
        """
        if messages:
            last_message = messages[-1].get("content", "")
            if any(kw in last_message for kw in ["无法", "坏了", "故障", "连不上", "打不开", "报错"]):
                return "我理解您遇到了技术问题。请提供更多详细信息，例如设备类型、操作系统和具体的错误信息，以便我更好地帮助您解决问题。"
            elif any(kw in last_message for kw in ["如何", "怎么", "什么", "请问"]):
                return "感谢您的提问！我是您的 IT 支持助手。为了更好地帮助您，请详细描述您的问题，我会尽力为您解答。"
            elif any(kw in last_message for kw in ["申请", "需要", "开通", "重置"]):
                return "好的，我可以帮助您处理服务请求。请告诉我您需要申请什么服务，我会引导您完成相关流程。"
        
        return "您好！我是您的 IT 支持助手。请问我可以帮您解决什么问题？"

    
    def _format_tools_for_openai(self, tools: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        将工具列表格式化为 OpenAI API 要求的格式
        
        Args:
            tools: 工具描述列表
        
        Returns:
            格式化后的工具列表
        """
        formatted_tools = []
        
        for tool in tools:
            formatted_tools.append({
                "type": "function",
                "function": {
                    "name": tool["name"],
                    "description": tool["description"],
                    "parameters": tool.get("parameters", {})
                }
            })
        
        return formatted_tools
    
    def _format_tool_call_response(self, message: Dict[str, Any]) -> str:
        """
        格式化工具调用响应为 JSON 字符串
        
        Args:
            message: 包含工具调用的消息对象
        
        Returns:
            JSON 格式的工具调用指令
        """
        tool_calls = message.get("tool_calls", [])
        if tool_calls:
            first_tool = tool_calls[0]
            tool_call = {
                "tool_name": first_tool.get("function", {}).get("name", ""),
                "arguments": json.loads(first_tool.get("function", {}).get("arguments", "{}"))
            }
            return json.dumps(tool_call)
        
        return json.dumps({"tool_name": "", "arguments": {}})
    
    async def extract_tool_call(self, response: str) -> Optional[Dict[str, Any]]:
        """
        从 LLM 响应中提取工具调用
        
        Args:
            response: LLM 响应文本
        
        Returns:
            工具调用字典（tool_name, arguments），如果不是工具调用则返回 None
        """
        try:
            data = json.loads(response)
            if "tool_name" in data and "arguments" in data:
                return data
        except json.JSONDecodeError:
            pass
        
        return None


llm_service = LLMService()