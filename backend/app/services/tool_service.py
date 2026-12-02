"""
工具调用服务模块

提供工具注册、管理和调用功能：
- 工具注册机制
- 工具调用执行
- 工具描述生成（用于 LLM 理解）
- 支持多工具协同调用

核心概念：
1. ToolDefinition: 工具定义（名称、描述、参数、函数）
2. ToolCall: 工具调用请求（工具名、参数）
3. ToolResult: 工具调用结果（成功/失败、返回值）
"""

import inspect
from typing import List, Dict, Any, Optional, Callable, get_type_hints
from dataclasses import dataclass, field
from app.services.jira import jira_service
from app.services.vector_store import vector_store


@dataclass
class ToolParameter:
    """工具参数定义"""
    name: str
    type: str
    description: str
    required: bool = True


@dataclass
class ToolDefinition:
    """工具定义"""
    name: str
    description: str
    parameters: List[ToolParameter]
    func: Callable


@dataclass
class ToolCall:
    """工具调用请求"""
    tool_name: str
    arguments: Dict[str, Any]


@dataclass
class ToolResult:
    """工具调用结果"""
    success: bool
    content: Any
    error: Optional[str] = None


class ToolService:
    """
    工具调用服务
    
    负责：
    - 注册可用工具
    - 生成工具描述（供 LLM 使用）
    - 执行工具调用
    """
    
    def __init__(self):
        self.tools: Dict[str, ToolDefinition] = {}
        self._register_default_tools()
    
    def _register_default_tools(self):
        """注册默认工具"""
        self.register_tool(
            name="search_knowledge_base",
            description="搜索知识库文档，用于回答用户关于 IT 支持的问题。当用户询问常见问题、故障排查、操作指南等问题时调用此工具。使用混合检索（BM25 + 向量检索 + RRF）算法。",
            func=self._search_knowledge_base
        )
        
        self.register_tool(
            name="hybrid_search",
            description="混合检索：使用 BM25 关键词检索和向量语义检索相结合，并通过 RRF 算法融合结果。适用于需要更高检索准确性的场景。",
            func=self._hybrid_search
        )
        
        self.register_tool(
            name="create_jira_ticket",
            description="创建 Jira 工单。仅在用户明确要求提交工单时调用此工具。需要提供工单标题、描述、优先级等信息。",
            func=self._create_jira_ticket
        )
        
        self.register_tool(
            name="get_ticket_status",
            description="查询 Jira 工单状态。当用户询问工单进度或状态时调用此工具。需要提供工单 key。",
            func=self._get_ticket_status
        )
        
        self.register_tool(
            name="sync_ticket_status",
            description="同步本地工单与 Jira 状态。用于更新本地工单记录的状态信息。",
            func=self._sync_ticket_status
        )
    
    def register_tool(self, name: str, description: str, func: Callable):
        """
        注册工具
        
        Args:
            name: 工具名称（英文，用于 LLM 调用）
            description: 工具描述（详细说明何时使用此工具）
            func: 工具执行函数
        """
        parameters = self._extract_parameters(func)
        tool_def = ToolDefinition(
            name=name,
            description=description,
            parameters=parameters,
            func=func
        )
        self.tools[name] = tool_def
    
    def _extract_parameters(self, func: Callable) -> List[ToolParameter]:
        """
        从函数签名提取参数信息
        
        Args:
            func: 工具函数
        
        Returns:
            参数定义列表
        """
        parameters = []
        sig = inspect.signature(func)
        type_hints = get_type_hints(func)
        
        for param_name, param in sig.parameters.items():
            # 跳过 self 参数
            if param_name == 'self':
                continue
            
            param_type = type_hints.get(param_name, str).__name__
            required = param.default == inspect.Parameter.empty
            
            parameters.append(ToolParameter(
                name=param_name,
                type=param_type,
                description=f"The {param_name} parameter",
                required=required
            ))
        
        return parameters
    
    def get_tool_descriptions(self) -> List[Dict[str, Any]]:
        """
        获取所有工具的描述列表（用于 LLM 的 tool_list）
        
        Returns:
            工具描述列表，格式符合 LLM 工具调用要求
        """
        descriptions = []
        for tool_name, tool_def in self.tools.items():
            params = {}
            for param in tool_def.parameters:
                params[param.name] = {
                    "type": param.type,
                    "description": param.description,
                    "required": param.required
                }
            
            descriptions.append({
                "name": tool_name,
                "description": tool_def.description,
                "parameters": params
            })
        
        return descriptions
    
    async def call_tool(self, tool_call: ToolCall) -> ToolResult:
        """
        执行工具调用
        
        Args:
            tool_call: 工具调用请求
        
        Returns:
            工具调用结果
        """
        tool_name = tool_call.tool_name
        
        if tool_name not in self.tools:
            return ToolResult(
                success=False,
                content=None,
                error=f"工具 {tool_name} 不存在"
            )
        
        tool_def = self.tools[tool_name]
        
        try:
            # 检查必需参数
            for param in tool_def.parameters:
                if param.required and param.name not in tool_call.arguments:
                    return ToolResult(
                        success=False,
                        content=None,
                        error=f"缺少必需参数: {param.name}"
                    )
            
            # 调用工具函数
            result = tool_def.func(**tool_call.arguments)
            
            # 如果是异步函数，需要 await
            if inspect.iscoroutine(result):
                result = await result
            
            return ToolResult(
                success=True,
                content=result
            )
        
        except Exception as e:
            return ToolResult(
                success=False,
                content=None,
                error=str(e)
            )
    
    def get_tool(self, name: str) -> Optional[ToolDefinition]:
        """获取工具定义"""
        return self.tools.get(name)
    
    def list_tools(self) -> List[str]:
        """获取所有工具名称列表"""
        return list(self.tools.keys())
    
    # ============ 工具实现函数 ============
    
    async def _search_knowledge_base(self, query: str, top_k: int = 3) -> List[Dict[str, Any]]:
        """
        搜索知识库文档（使用混合检索：BM25 + 向量检索 + RRF）
        
        Args:
            query: 搜索关键词
            top_k: 返回结果数量（默认 3）
        
        Returns:
            文档列表，包含 content、source、score、fusion_score
        """
        return await vector_store.hybrid_search(query, top_k=top_k)
    
    async def _hybrid_search(
        self, 
        query: str, 
        top_k: int = 5, 
        strategy: str = "rrf",
        bm25_weight: float = 0.5,
        vector_weight: float = 0.5
    ) -> List[Dict[str, Any]]:
        """
        混合检索：BM25 + 向量检索 + RRF 融合
        
        Args:
            query: 搜索关键词
            top_k: 返回结果数量（默认 5）
            strategy: 融合策略，支持 "rrf"（默认）、"weighted"、"concat"
            bm25_weight: BM25 结果的权重（0.0-1.0，默认 0.5）
            vector_weight: 向量检索结果的权重（0.0-1.0，默认 0.5）
        
        Returns:
            融合后的文档列表，包含 content、source、title、score、fusion_score
        """
        return await vector_store.hybrid_search(
            query,
            top_k=top_k,
            strategy=strategy,
            bm25_weight=bm25_weight,
            vector_weight=vector_weight
        )
    
    async def _create_jira_ticket(
        self,
        summary: str,
        description: str,
        issue_type: str = "Task",
        priority: str = "Medium"
    ) -> Dict[str, Any]:
        """
        创建 Jira 工单
        
        Args:
            summary: 工单标题
            description: 工单描述
            issue_type: 工单类型（默认 Task）
            priority: 优先级（默认 Medium）
        
        Returns:
            工单信息，包含 key、id、url
        """
        result = jira_service.create_issue(
            project_key="SUBV",
            summary=summary,
            description=description,
            issue_type=issue_type,
            priority=priority
        )
        return {
            "key": result.get("key"),
            "id": result.get("id"),
            "url": result.get("self")
        }
    
    async def _get_ticket_status(self, ticket_key: str) -> Dict[str, Any]:
        """
        查询 Jira 工单状态
        
        Args:
            ticket_key: 工单 key（如 SUBV-123）
        
        Returns:
            工单状态信息
        """
        issue = jira_service.get_issue(ticket_key)
        return {
            "key": issue["key"],
            "summary": issue["fields"]["summary"],
            "status": issue["fields"]["status"]["name"],
            "priority": issue["fields"]["priority"]["name"],
            "updated": issue.get("fields", {}).get("updated", "")
        }
    
    async def _sync_ticket_status(self, ticket_keys: List[str]) -> List[Dict[str, Any]]:
        """
        同步多个工单状态
        
        Args:
            ticket_keys: 工单 key 列表
        
        Returns:
            工单状态列表
        """
        return jira_service.get_issues_by_keys(ticket_keys)


tool_service = ToolService()