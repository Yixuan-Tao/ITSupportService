"""
向量存储服务模块

基于 Qdrant 向量数据库提供：
- 集合管理（创建、删除）
- 文档写入（add_documents）
- 向量检索（search）
- ReQuery检索（search_with_requery）
- 混合检索（hybrid_search）: BM25 + 向量检索 + RRF 融合

用于 RAG 系统的文档存储和相似度检索。
"""

import os
import uuid
from typing import List, Dict, Any
from qdrant_client import QdrantClient
from qdrant_client.models import Distance, VectorParams, PointStruct
from app.services.embedding import embedding_service
from app.services.bm25_retriever import bm25_retriever
from app.services.rrf_fusion import hybrid_search, RRFConfig


class VectorStore:
    def __init__(self):
        self.client = QdrantClient(
            host=os.getenv("QDRANT_HOST", "localhost"),
            port=int(os.getenv("QDRANT_PORT", "6333"))
        )
        self.collection_name = "it_support_docs"
        self.vector_size = int(os.getenv("QWEN_EMBEDDING_DIMENSION", "1024"))

    def create_collection(self, vector_size: int = None):
        if vector_size is None:
            vector_size = self.vector_size
        self.client.recreate_collection(
            collection_name=self.collection_name,
            vectors_config=VectorParams(size=vector_size, distance=Distance.COSINE)
        )

    async def add_documents(self, documents: List[dict], start_id: int = None):
        points = []
        for i, doc in enumerate(documents):
            embedding = await embedding_service.get_embedding(doc["content"])
            doc_id = (start_id + i) if start_id is not None else i
            points.append(
                PointStruct(
                    id=doc_id,
                    vector=embedding,
                    payload={
                        "content": doc["content"],
                        "source": doc.get("source", ""),
                        "title": doc.get("title", "")
                    }
                )
            )
        if points:
            self.client.upsert(
                collection_name=self.collection_name,
                points=points
            )

    async def search(self, query: str, top_k: int = 5) -> List[dict]:
        query_embedding = await embedding_service.get_embedding(query)

        results = self.client.query_points(
            collection_name=self.collection_name,
            query=query_embedding,
            limit=top_k
        )

        return [
            {
                "content": hit.payload.get("content", ""),
                "source": hit.payload.get("source", ""),
                "score": hit.score
            }
            for hit in results.points
        ]

    async def search_with_requery(self, query: str, top_k: int = 5) -> List[dict]:
        """
        使用 ReQuery 机制进行检索

        ReQuery 策略：
        1. 对原始查询进行扩展，生成多个语义相关的查询变体
        2. 对每个变体进行向量检索
        3. 对检索结果进行去重和排序
        4. 返回最相关的结果

        Args:
            query: 原始用户查询
            top_k: 每次检索返回的结果数

        Returns:
            去重后的相关文档列表，按相似度排序
        """
        expanded_queries = await embedding_service.get_query_expansion(query)
        
        all_results: Dict[str, dict] = {}
        
        for expanded_query in expanded_queries:
            query_embedding = await embedding_service.get_embedding(expanded_query)
            
            results = self.client.query_points(
                collection_name=self.collection_name,
                query=query_embedding,
                limit=top_k
            )
            
            for hit in results.points:
                doc_key = hit.payload.get("content", "")[:100]
                
                if doc_key not in all_results or hit.score > all_results[doc_key]["score"]:
                    all_results[doc_key] = {
                        "content": hit.payload.get("content", ""),
                        "source": hit.payload.get("source", ""),
                        "score": hit.score
                    }
        
        sorted_results = sorted(all_results.values(), key=lambda x: x["score"], reverse=True)
        
        return sorted_results[:top_k]

    async def hybrid_search(
        self, 
        query: str, 
        top_k: int = 5, 
        strategy: str = "rrf",
        bm25_weight: float = 0.5,
        vector_weight: float = 0.5,
        rrf_k: int = 60
    ) -> List[Dict[str, Any]]:
        """
        混合检索：BM25 + 向量检索 + RRF 融合
        
        使用 BM25 进行关键词检索，同时使用向量检索进行语义检索，
        最后使用 RRF（Reciprocal Rank Fusion）算法将两个结果融合。
        
        Args:
            query: 搜索查询
            top_k: 返回结果数量
            strategy: 融合策略，支持 "rrf", "weighted", "concat"
            bm25_weight: BM25 结果的权重（仅对 rrf 和 weighted 策略生效）
            vector_weight: 向量检索结果的权重（仅对 rrf 和 weighted 策略生效）
            rrf_k: RRF 公式中的常数 k（仅对 rrf 策略生效）
        
        Returns:
            融合后的文档列表，包含 content、source、title、score、fusion_score
        """
        bm25_results = bm25_retriever.search(query, top_k=top_k * 2)
        
        vector_results = await self.search_with_requery(query, top_k=top_k * 2)
        
        if not bm25_results:
            return vector_results[:top_k]
        
        if not vector_results:
            return bm25_results[:top_k]
        
        fused_results = hybrid_search(
            bm25_results,
            vector_results,
            strategy=strategy,
            bm25_weight=bm25_weight,
            vector_weight=vector_weight,
            k=rrf_k,
            top_k=top_k
        )
        
        return fused_results

    async def sync_bm25_index(self):
        """
        同步 BM25 索引与向量数据库
        
        将向量数据库中的所有文档同步到 BM25 检索器中，确保两个检索系统的数据一致。
        """
        try:
            results = self.client.scroll(
                collection_name=self.collection_name,
                limit=1000
            )
            
            documents = []
            for point in results.points:
                documents.append({
                    "content": point.payload.get("content", ""),
                    "source": point.payload.get("source", ""),
                    "title": point.payload.get("title", "")
                })
            
            if documents:
                bm25_retriever.build_index(documents)
                bm25_retriever.save_index()
                return {"success": True, "document_count": len(documents)}
            else:
                return {"success": False, "message": "No documents found in vector store"}
        
        except Exception as e:
            return {"success": False, "message": str(e)}


vector_store = VectorStore()
