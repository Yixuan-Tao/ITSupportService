"""
BM25 检索器模块

提供基于 BM25 算法的关键词检索功能，用于与向量检索进行混合检索。

BM25 (Best Matching 25) 是一种经典的信息检索排序算法，
通过计算词频和文档长度来评估文档与查询的相关性。
"""

import os
import json
from typing import List, Dict, Any, Optional
from rank_bm25 import BM25Okapi
import jieba


class BM25Retriever:
    """
    BM25 检索器类
    
    提供文档索引和关键词检索功能，支持中文分词。
    """

    def __init__(self):
        self.bm25 = None
        self.documents = []
        self.corpus = []
        self.index_path = os.path.join(
            os.path.dirname(__file__), 
            "../../data/bm25_index.json"
        )

    def _tokenize(self, text: str) -> List[str]:
        """
        中文分词处理
        
        Args:
            text: 输入文本
            
        Returns:
            分词后的词列表
        """
        return [word for word in jieba.cut(text) if word.strip()]

    def build_index(self, documents: List[Dict[str, Any]]):
        """
        构建 BM25 索引
        
        Args:
            documents: 文档列表，每个文档包含 content、source、title 字段
        """
        self.documents = documents
        self.corpus = [self._tokenize(doc["content"]) for doc in documents]
        self.bm25 = BM25Okapi(self.corpus)

    def add_documents(self, documents: List[Dict[str, Any]]):
        """
        增量添加文档到索引
        
        Args:
            documents: 新增文档列表
        """
        self.documents.extend(documents)
        self.corpus.extend([self._tokenize(doc["content"]) for doc in documents])
        self.bm25 = BM25Okapi(self.corpus)

    def search(self, query: str, top_k: int = 5) -> List[Dict[str, Any]]:
        """
        执行 BM25 检索
        
        Args:
            query: 搜索查询
            top_k: 返回结果数量
            
        Returns:
            检索结果列表，包含 content、source、score、title
        """
        if not self.bm25 or not self.documents:
            return []

        query_tokens = self._tokenize(query)
        
        if not query_tokens:
            return []

        scores = self.bm25.get_scores(query_tokens)
        
        results = []
        for idx, score in enumerate(scores):
            if score > 0:
                results.append({
                    "content": self.documents[idx]["content"],
                    "source": self.documents[idx].get("source", ""),
                    "title": self.documents[idx].get("title", ""),
                    "score": float(score)
                })

        results.sort(key=lambda x: x["score"], reverse=True)
        
        return results[:top_k]

    def save_index(self, path: Optional[str] = None):
        """
        保存索引到文件
        
        Args:
            path: 保存路径，默认为默认索引路径
        """
        save_path = path or self.index_path
        
        os.makedirs(os.path.dirname(save_path), exist_ok=True)
        
        index_data = {
            "documents": self.documents,
            "corpus": self.corpus
        }
        
        with open(save_path, "w", encoding="utf-8") as f:
            json.dump(index_data, f, ensure_ascii=False, indent=2)

    def load_index(self, path: Optional[str] = None):
        """
        从文件加载索引
        
        Args:
            path: 加载路径，默认为默认索引路径
        """
        load_path = path or self.index_path
        
        if not os.path.exists(load_path):
            return
        
        with open(load_path, "r", encoding="utf-8") as f:
            index_data = json.load(f)
        
        self.documents = index_data.get("documents", [])
        self.corpus = index_data.get("corpus", [])
        
        if self.corpus:
            self.bm25 = BM25Okapi(self.corpus)

    def is_indexed(self) -> bool:
        """
        检查是否已构建索引
        
        Returns:
            是否已有索引
        """
        return self.bm25 is not None and len(self.documents) > 0


bm25_retriever = BM25Retriever()