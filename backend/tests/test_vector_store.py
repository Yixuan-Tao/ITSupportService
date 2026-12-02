"""
向量存储服务单元测试
"""

import pytest
from unittest.mock import patch, MagicMock
from app.services.vector_store import VectorStore


class TestVectorStore:
    """测试向量存储服务"""

    @patch('app.services.vector_store.QdrantClient')
    @patch('app.services.vector_store.embedding_service')
    def test_add_documents(self, mock_embedding, mock_client):
        """测试添加文档"""
        vector_store = VectorStore()
        
        mock_embedding.get_embedding.return_value = [0.1] * 1024
        
        documents = [
            {"content": "测试文档1", "source": "test1.md", "title": "测试1"},
            {"content": "测试文档2", "source": "test2.md", "title": "测试2"}
        ]
        
        vector_store.add_documents(documents)
        
        mock_embedding.get_embedding.assert_called()
        mock_client.return_value.upsert.assert_called()

    @patch('app.services.vector_store.QdrantClient')
    @patch('app.services.vector_store.embedding_service')
    def test_search(self, mock_embedding, mock_client):
        """测试向量检索"""
        vector_store = VectorStore()
        
        mock_embedding.get_embedding.return_value = [0.1] * 1024
        
        mock_point = MagicMock()
        mock_point.payload = {"content": "测试内容", "source": "test.md"}
        mock_point.score = 0.85
        mock_result = MagicMock()
        mock_result.points = [mock_point]
        mock_client.return_value.query_points.return_value = mock_result
        
        results = vector_store.search("测试查询", top_k=3)
        
        assert len(results) == 1
        assert results[0]["content"] == "测试内容"
        assert results[0]["source"] == "test.md"
        assert results[0]["score"] == 0.85

    @patch('app.services.vector_store.QdrantClient')
    @patch('app.services.vector_store.embedding_service')
    def test_search_empty_results(self, mock_embedding, mock_client):
        """测试空结果检索"""
        vector_store = VectorStore()
        
        mock_embedding.get_embedding.return_value = [0.1] * 1024
        
        mock_result = MagicMock()
        mock_result.points = []
        mock_client.return_value.query_points.return_value = mock_result
        
        results = vector_store.search("测试查询")
        
        assert len(results) == 0

    @patch('app.services.vector_store.QdrantClient')
    def test_create_collection(self, mock_client):
        """测试创建集合"""
        vector_store = VectorStore()
        
        vector_store.create_collection()
        
        mock_client.return_value.recreate_collection.assert_called_once()

    @patch('app.services.vector_store.QdrantClient')
    @patch('app.services.vector_store.embedding_service')
    def test_search_with_requery(self, mock_embedding, mock_client):
        """测试 ReQuery 检索"""
        vector_store = VectorStore()
        
        mock_embedding.get_embedding.return_value = [0.1] * 1024
        mock_embedding.get_query_expansion.return_value = ["查询1", "查询2"]
        
        mock_point1 = MagicMock()
        mock_point1.payload = {"content": "测试内容1", "source": "test1.md"}
        mock_point1.score = 0.9
        
        mock_point2 = MagicMock()
        mock_point2.payload = {"content": "测试内容2", "source": "test2.md"}
        mock_point2.score = 0.8
        
        mock_result = MagicMock()
        mock_result.points = [mock_point1, mock_point2]
        mock_client.return_value.query_points.return_value = mock_result
        
        results = vector_store.search_with_requery("测试查询", top_k=5)
        
        assert len(results) == 2
        assert results[0]["score"] == 0.9
        assert results[1]["score"] == 0.8