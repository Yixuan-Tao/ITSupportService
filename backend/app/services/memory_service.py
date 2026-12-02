"""
长对话记忆服务模块

提供长对话记忆管理功能：
- 对话历史存储与检索
- 基于向量的上下文匹配
- 记忆摘要生成
- 支持跨会话上下文理解

核心概念：
1. MemoryItem: 记忆项（用户消息、助手回复、时间戳）
2. Vector Memory: 将对话历史向量化存储，支持相似性检索
3. Summary Memory: 对长对话进行摘要，减少上下文长度
"""

import os
import json
from typing import List, Dict, Any, Optional
from datetime import datetime, timedelta
from dataclasses import dataclass, field
from qdrant_client import QdrantClient
from qdrant_client.models import Distance, VectorParams, PointStruct
from app.services.embedding import embedding_service


@dataclass
class MemoryItem:
    """
    记忆项数据结构
    
    存储单轮对话的信息，用于后续检索和上下文理解。
    """
    conversation_id: str          # 会话 ID
    user_message: str             # 用户消息
    assistant_response: str       # 助手回复
    timestamp: datetime           # 时间戳
    intent: Optional[str] = None  # 意图类型
    tags: List[str] = field(default_factory=list)  # 标签


@dataclass
class MemorySummary:
    """
    记忆摘要数据结构
    
    对一段对话历史的摘要，用于长对话上下文压缩。
    """
    conversation_id: str          # 会话 ID
    summary: str                  # 摘要内容
    timestamp: datetime           # 生成时间
    message_count: int            # 涵盖的消息数量


class MemoryService:
    """
    长对话记忆服务
    
    负责：
    - 存储对话记忆到向量数据库
    - 检索相关的历史对话
    - 生成对话摘要
    - 管理记忆的生命周期
    """
    
    def __init__(self):
        self.client = QdrantClient(
            host=os.getenv("QDRANT_HOST", "localhost"),
            port=int(os.getenv("QDRANT_PORT", "6333"))
        )
        self.memory_collection = "conversation_memory"
        self.summary_collection = "conversation_summaries"
        self._init_collections()
    
    def _init_collections(self):
        """初始化向量数据库集合"""
        try:
            self.client.get_collection(self.memory_collection)
        except Exception:
            self.client.create_collection(
                collection_name=self.memory_collection,
                vectors_config=VectorParams(size=1024, distance=Distance.COSINE)
            )
        
        try:
            self.client.get_collection(self.summary_collection)
        except Exception:
            self.client.create_collection(
                collection_name=self.summary_collection,
                vectors_config=VectorParams(size=1024, distance=Distance.COSINE)
            )
    
    async def add_memory(self, item: MemoryItem) -> bool:
        """
        添加记忆项
        
        Args:
            item: 记忆项
        
        Returns:
            是否成功添加
        """
        try:
            content = f"用户：{item.user_message}\n助手：{item.assistant_response}"
            embedding = await embedding_service.get_embedding(content)
            
            point = PointStruct(
                id=self._generate_id(item.conversation_id, item.timestamp),
                vector=embedding,
                payload={
                    "conversation_id": item.conversation_id,
                    "user_message": item.user_message,
                    "assistant_response": item.assistant_response,
                    "timestamp": item.timestamp.isoformat(),
                    "intent": item.intent or "",
                    "tags": item.tags,
                    "content": content
                }
            )
            
            self.client.upsert(
                collection_name=self.memory_collection,
                points=[point]
            )
            return True
        except Exception as e:
            print(f"添加记忆失败: {e}")
            return False
    
    async def retrieve_memories(
        self,
        query: str,
        conversation_id: Optional[str] = None,
        top_k: int = 3,
        time_window_hours: Optional[int] = 24,
        min_score: float = 0.92
    ) -> List[Dict[str, Any]]:
        """
        检索相关记忆
        
        Args:
            query: 查询文本
            conversation_id: 会话 ID（可选，限制检索范围）
            top_k: 返回结果数量
            time_window_hours: 时间窗口（小时），只检索最近的记忆
            min_score: 最小相似度阈值，低于此值的记忆不返回（默认0.92，非常严格）
        
        Returns:
            相关记忆列表
        """
        try:
            query_embedding = await embedding_service.get_embedding(query)
            
            results = self.client.query_points(
                collection_name=self.memory_collection,
                query=query_embedding,
                limit=top_k * 3
            )
            
            memories = []
            seen_messages = set()
            
            for hit in results.points:
                if hit.score < min_score:
                    continue
                
                payload = hit.payload
                
                if conversation_id and payload.get("conversation_id") != conversation_id:
                    continue
                
                if time_window_hours:
                    try:
                        timestamp = datetime.fromisoformat(payload.get("timestamp", ""))
                        if (datetime.now() - timestamp).total_seconds() > time_window_hours * 3600:
                            continue
                    except:
                        continue
                
                user_msg = payload.get("user_message", "")
                if user_msg in seen_messages:
                    continue
                seen_messages.add(user_msg)
                
                memories.append({
                    "user_message": user_msg,
                    "assistant_response": payload.get("assistant_response", ""),
                    "timestamp": payload.get("timestamp", ""),
                    "intent": payload.get("intent", ""),
                    "score": hit.score
                })
            
            return sorted(memories, key=lambda x: x["score"], reverse=True)[:top_k]
        
        except Exception as e:
            print(f"检索记忆失败: {e}")
            return []
    
    async def get_conversation_history(self, conversation_id: str, limit: int = 20) -> List[Dict[str, Any]]:
        """
        获取指定会话的历史记忆
        
        Args:
            conversation_id: 会话 ID
            limit: 返回数量限制
        
        Returns:
            会话历史列表（按时间排序）
        """
        try:
            filter_condition = {
                "must": [{
                    "key": "conversation_id",
                    "match": {"value": conversation_id}
                }]
            }
            
            results = self.client.scroll(
                collection_name=self.memory_collection,
                scroll_filter=filter_condition,
                limit=limit
            )
            
            memories = []
            for hit in results[0]:
                payload = hit.payload
                memories.append({
                    "user_message": payload.get("user_message", ""),
                    "assistant_response": payload.get("assistant_response", ""),
                    "timestamp": payload.get("timestamp", ""),
                    "intent": payload.get("intent", "")
                })
            
            return sorted(memories, key=lambda x: x["timestamp"])
        
        except Exception as e:
            print(f"获取会话历史失败: {e}")
            return []
    
    def _generate_id(self, conversation_id: str, timestamp: datetime) -> int:
        """生成唯一的记忆项 ID"""
        timestamp_int = int(timestamp.timestamp() * 1000)
        hash_part = hash(conversation_id) % 1000000
        return timestamp_int + hash_part
    
    async def cleanup_old_memories(self, days_to_keep: int = 30) -> int:
        """
        清理过期记忆
        
        Args:
            days_to_keep: 保留天数
        
        Returns:
            删除的记忆数量
        """
        try:
            cutoff_time = datetime.now() - timedelta(days=days_to_keep)
            cutoff_timestamp = cutoff_time.isoformat()
            
            filter_condition = {
                "must_not": [{
                    "key": "timestamp",
                    "range": {"gte": cutoff_timestamp}
                }]
            }
            
            result = self.client.delete(
                collection_name=self.memory_collection,
                points_selector=filter_condition
            )
            
            return result.deleted_count if hasattr(result, 'deleted_count') else 0
        
        except Exception as e:
            print(f"清理记忆失败: {e}")
            return 0
    
    async def delete_conversation_memories(self, conversation_id: str) -> int:
        """
        删除指定会话的所有记忆
        
        Args:
            conversation_id: 会话 ID
        
        Returns:
            删除的记忆数量
        """
        try:
            filter_condition = {
                "must": [{
                    "key": "conversation_id",
                    "match": {"value": conversation_id}
                }]
            }
            
            result = self.client.delete(
                collection_name=self.memory_collection,
                points_selector=filter_condition
            )
            
            return result.deleted_count if hasattr(result, 'deleted_count') else 0
        
        except Exception as e:
            print(f"删除会话记忆失败: {e}")
            return 0
    
    async def clear_all_memories(self) -> int:
        """
        清空所有记忆（谨慎使用）
        
        Returns:
            删除的记忆数量
        """
        try:
            result = self.client.delete(
                collection_name=self.memory_collection,
                points_selector={}
            )
            
            return result.deleted_count if hasattr(result, 'deleted_count') else 0
        
        except Exception as e:
            print(f"清空记忆失败: {e}")
            return 0


memory_service = MemoryService()
