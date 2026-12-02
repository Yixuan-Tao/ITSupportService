"""
RRF (Reciprocal Rank Fusion) 融合算法模块

提供将多个检索系统结果融合的功能：
- BM25 检索结果
- 向量检索结果
- 使用 RRF 算法进行融合排序

RRF 公式:
score(doc) = sum(1 / (k + rank(doc_i)))

其中:
- k 是一个常数，通常取值 60
- rank(doc_i) 是文档在第 i 个检索系统中的排名（从 1 开始）
"""

from typing import List, Dict, Any


class RRFConfig:
    """
    RRF 融合配置
    
    Attributes:
        k: RRF 公式中的常数，默认 60
        bm25_weight: BM25 结果的权重
        vector_weight: 向量检索结果的权重
        top_k: 每个检索系统返回的结果数量
    """
    def __init__(self):
        self.k: int = 60
        self.bm25_weight: float = 0.5
        self.vector_weight: float = 0.5
        self.top_k: int = 10


def reciprocal_rank_fusion(
    bm25_results: List[Dict[str, Any]],
    vector_results: List[Dict[str, Any]],
    config: RRFConfig = None
) -> List[Dict[str, Any]]:
    """
    使用 RRF 算法融合 BM25 和向量检索结果
    
    Args:
        bm25_results: BM25 检索结果列表
        vector_results: 向量检索结果列表
        config: RRF 配置参数
        
    Returns:
        融合后的结果列表，按融合分数排序
    """
    if config is None:
        config = RRFConfig()
    
    doc_scores = {}
    
    def _process_results(results: List[Dict[str, Any]], weight: float, source_name: str):
        for rank, doc in enumerate(results, 1):
            doc_key = doc["content"][:100] if len(doc["content"]) > 100 else doc["content"]
            
            rrf_score = 1.0 / (config.k + rank)
            
            if doc_key not in doc_scores:
                doc_scores[doc_key] = {
                    "content": doc["content"],
                    "source": doc.get("source", ""),
                    "title": doc.get("title", ""),
                    "bm25_score": 0.0,
                    "vector_score": 0.0,
                    "fusion_score": 0.0,
                    "sources": []
                }
            
            if source_name == "bm25":
                doc_scores[doc_key]["bm25_score"] = doc.get("score", 0.0)
            else:
                doc_scores[doc_key]["vector_score"] = doc.get("score", 0.0)
            
            doc_scores[doc_key]["fusion_score"] += weight * rrf_score
            
            if source_name not in doc_scores[doc_key]["sources"]:
                doc_scores[doc_key]["sources"].append(source_name)
    
    _process_results(bm25_results, config.bm25_weight, "bm25")
    _process_results(vector_results, config.vector_weight, "vector")
    
    fused_results = sorted(
        doc_scores.values(),
        key=lambda x: x["fusion_score"],
        reverse=True
    )
    
    return fused_results[:config.top_k]


def hybrid_search(
    bm25_results: List[Dict[str, Any]],
    vector_results: List[Dict[str, Any]],
    strategy: str = "rrf",
    **kwargs
) -> List[Dict[str, Any]]:
    """
    混合检索入口函数
    
    Args:
        bm25_results: BM25 检索结果
        vector_results: 向量检索结果
        strategy: 融合策略，支持 "rrf", "weighted", "concat"
        kwargs: 额外参数
        
    Returns:
        融合后的结果列表
    """
    if strategy == "rrf":
        config = RRFConfig()
        if "k" in kwargs:
            config.k = kwargs["k"]
        if "bm25_weight" in kwargs:
            config.bm25_weight = kwargs["bm25_weight"]
        if "vector_weight" in kwargs:
            config.vector_weight = kwargs["vector_weight"]
        if "top_k" in kwargs:
            config.top_k = kwargs["top_k"]
        return reciprocal_rank_fusion(bm25_results, vector_results, config)
    
    elif strategy == "weighted":
        bm25_weight = kwargs.get("bm25_weight", 0.5)
        vector_weight = kwargs.get("vector_weight", 0.5)
        top_k = kwargs.get("top_k", 10)
        
        all_docs = {}
        
        for doc in bm25_results:
            doc_key = doc["content"][:100]
            if doc_key not in all_docs:
                all_docs[doc_key] = doc.copy()
                all_docs[doc_key]["fusion_score"] = doc.get("score", 0.0) * bm25_weight
            else:
                all_docs[doc_key]["fusion_score"] += doc.get("score", 0.0) * bm25_weight
        
        for doc in vector_results:
            doc_key = doc["content"][:100]
            if doc_key not in all_docs:
                all_docs[doc_key] = doc.copy()
                all_docs[doc_key]["fusion_score"] = doc.get("score", 0.0) * vector_weight
            else:
                all_docs[doc_key]["fusion_score"] += doc.get("score", 0.0) * vector_weight
        
        return sorted(all_docs.values(), key=lambda x: x["fusion_score"], reverse=True)[:top_k]
    
    elif strategy == "concat":
        top_k = kwargs.get("top_k", 10)
        bm25_count = kwargs.get("bm25_count", 5)
        vector_count = kwargs.get("vector_count", 5)
        
        seen = set()
        results = []
        
        for doc in bm25_results[:bm25_count]:
            doc_key = doc["content"][:100]
            if doc_key not in seen:
                seen.add(doc_key)
                results.append(doc)
        
        for doc in vector_results[:vector_count]:
            doc_key = doc["content"][:100]
            if doc_key not in seen:
                seen.add(doc_key)
                results.append(doc)
        
        return results[:top_k]
    
    else:
        raise ValueError(f"Unknown strategy: {strategy}")
