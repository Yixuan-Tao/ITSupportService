"""
Embedding 服务模块

提供文本向量嵌入功能：
- 单文本嵌入：get_embedding()
- 批量文本嵌入：get_embeddings()

使用 Qwen Embedding API 生成向量。
向量用于后续的相似度检索（RAG）。
"""

import os
from typing import List
import asyncio
from http import HTTPStatus
from dashscope import MultiModalEmbedding


class EmbeddingService:
    """
    文本嵌入服务类

    使用 Qwen API 将文本转换为高维向量。
    这些向量可以用于文本相似度计算和向量检索。
    """

    def __init__(self):
        # 与 LLM 服务共用环境变量中的 API Key
        self.api_key = os.getenv("QWEN_API_KEY", "")
        self.model = os.getenv("QWEN_EMBEDDING_MODEL", "tongyi-embedding-vision-plus-2026-03-06")
        self.dimension = int(os.getenv("QWEN_EMBEDDING_DIMENSION", "1024"))

    async def get_embedding(self, text: str) -> List[float]:
        """
        将单个文本转换为向量

        Args:
            text: 输入文本

        Returns:
            浮点数向量列表

        Raises:
            Exception: API 调用失败时抛出
        """
        # 使用线程池执行同步的 dashscope 调用
        loop = asyncio.get_event_loop()
        
        def sync_call():
            input_data = [{"text": text}]
            
            resp = MultiModalEmbedding.call(
                api_key=self.api_key,
                model=self.model,
                input=input_data,
                dimension=self.dimension
            )
            
            if resp.status_code == HTTPStatus.OK:
                return resp.output["embeddings"][0]["embedding"]
            else:
                # 尝试回退到 text-embedding-v3
                try:
                    from dashscope import TextEmbedding
                    fallback_resp = TextEmbedding.call(
                        api_key=self.api_key,
                        model="text-embedding-v3",
                        input=text
                    )
                    if fallback_resp.status_code == HTTPStatus.OK:
                        return fallback_resp.output["embeddings"][0]["embedding"]
                except:
                    pass
                raise Exception(f"API 调用失败: {resp.code}, {resp.message}")
        
        return await loop.run_in_executor(None, sync_call)

    async def get_embeddings(self, texts: List[str]) -> List[List[float]]:
        """
        将多个文本批量转换为向量

        Args:
            texts: 文本列表

        Returns:
            多个向量组成的列表
        """
        embeddings = []
        for text in texts:
            embedding = await self.get_embedding(text)
            embeddings.append(embedding)
        return embeddings

    async def get_query_expansion(self, query: str) -> List[str]:
        """
        生成查询扩展语句用于 ReQuery
        
        根据原始查询生成多个语义相关的查询变体，
        帮助检索到更多相关内容。
        
        Args:
            query: 原始用户查询
            
        Returns:
            扩展后的查询列表，包含原始查询和变体
        """
        base_queries = [query]
        
        if len(query) < 20:
            question_words = ["如何", "怎么", "什么", "为什么", "哪里", "何时"]
            prefixes = ["请问", "请教", "咨询"]
            
            for prefix in prefixes:
                if not any(query.startswith(p) for p in question_words + prefixes):
                    base_queries.append(f"{prefix}{query}")
                    break
            
            for qw in question_words:
                if not query.startswith(qw):
                    base_queries.append(f"{qw}{query}")
                    break
        
        synonyms = {
            "VPN": ["虚拟专用网络", "远程连接", "内网访问"],
            "邮箱": ["邮件", "企业邮箱", "outlook"],
            "密码": ["口令", "登录密码", "账户密码"],
            "网络": ["网络连接", "上网", "网络故障"],
            "电脑": ["计算机", "PC", "笔记本"],
            "软件": ["应用程序", "APP", "安装程序"],
            "账号": ["账户", "用户账号", "登录账号"],
        }
        
        expanded_query = query
        for key, values in synonyms.items():
            if key in query:
                for value in values:
                    if value not in expanded_query:
                        expanded_query = expanded_query.replace(key, f"{key}或{value}")
        
        if expanded_query != query:
            base_queries.append(expanded_query)
        
        return list(set(base_queries))[:5]


# 全局单例实例，供其他模块导入使用
embedding_service = EmbeddingService()
