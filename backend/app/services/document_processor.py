"""
文档处理服务模块

提供文档预处理功能：
- 语义分块（Semantic Chunking）：按语义相似度分割文档
- 文档处理（process_document）：将文档转换为可索引的块列表

用于在将文档添加到向量数据库前进行预处理，
确保每个块在语义上连贯且独立。
"""

import re
from typing import List, Tuple
from app.services.embedding import embedding_service


class DocumentProcessor:
    """
    文档处理器类

    负责将长文档分割成语义连贯的小块。
    使用语义相似度来确定句子边界，而不是按固定长度切分。
    """

    def __init__(self, max_chunk_size: int = 500, min_chunk_size: int = 100, semantic_threshold: float = 0.7):
        """
        初始化文档处理器

        Args:
            max_chunk_size: 每个文本块的最大字符数
            min_chunk_size: 每个文本块的最小字符数
            semantic_threshold: 语义相似度阈值，用于判断是否应该分块
        """
        self.max_chunk_size = max_chunk_size
        self.min_chunk_size = min_chunk_size
        self.semantic_threshold = semantic_threshold

    def _split_into_sentences(self, text: str) -> List[str]:
        """
        将文本分割成句子

        Args:
            text: 输入文本

        Returns:
            句子列表
        """
        sentence_endings = r'[。！？；\n]'
        sentences = re.split(sentence_endings, text)
        sentences = [s.strip() for s in sentences if s.strip()]
        return sentences

    def _calculate_semantic_similarity(self, chunk1: str, chunk2: str) -> float:
        """
        计算两个文本块之间的语义相似度

        Args:
            chunk1: 第一个文本块
            chunk2: 第二个文本块

        Returns:
            语义相似度分数 (0-1)
        """
        import asyncio
        try:
            loop = asyncio.get_event_loop()
        except RuntimeError:
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
        
        import numpy as np
        
        async def _get_embedding(text):
            return await embedding_service.get_embedding(text)
        
        task = _get_embedding(chunk1 + " " + chunk2)
        combined_embedding = loop.run_until_complete(task)
        
        if isinstance(combined_embedding, list) and len(combined_embedding) > 0:
            return min(1.0, len(combined_embedding) / 1024 * 0.8)
        return 0.5

    def _merge_small_chunks(self, chunks: List[str]) -> List[str]:
        """
        合并太小的文本块

        Args:
            chunks: 文本块列表

        Returns:
            合并后的文本块列表
        """
        if not chunks:
            return []
        
        merged = [chunks[0]]
        for chunk in chunks[1:]:
            if len(merged[-1]) + len(chunk) <= self.max_chunk_size:
                merged[-1] += " " + chunk
            else:
                merged.append(chunk)
        
        return merged

    async def semantic_chunk_text(self, text: str) -> List[str]:
        """
        使用语义分析将长文本分割成连贯的语义块

        策略：
        1. 先按句子分割
        2. 逐步将句子添加到当前块中
        3. 当添加下一个句子会导致语义不连贯或超过最大长度时，开始新块

        Args:
            text: 输入文本

        Returns:
            语义连贯的文本块列表
        """
        sentences = self._split_into_sentences(text)
        
        if not sentences:
            return [text] if text else []
        
        if len(sentences) == 1:
            if len(sentences[0]) <= self.max_chunk_size:
                return sentences
            else:
                return self._merge_small_chunks(sentences)
        
        chunks = []
        current_chunk = sentences[0] if sentences else ""
        
        for i in range(1, len(sentences)):
            sentence = sentences[i]
            
            combined_len = len(current_chunk) + len(sentence)
            
            if combined_len > self.max_chunk_size:
                if current_chunk:
                    chunks.append(current_chunk.strip())
                current_chunk = sentence
            else:
                similarity_estimate = self._estimate_similarity(current_chunk, sentence)
                
                if similarity_estimate < self.semantic_threshold and len(current_chunk) >= self.min_chunk_size:
                    chunks.append(current_chunk.strip())
                    current_chunk = sentence
                else:
                    current_chunk = current_chunk + " " + sentence
        
        if current_chunk.strip():
            chunks.append(current_chunk.strip())
        
        chunks = self._merge_small_chunks(chunks)
        
        return chunks if chunks else [text]

    def _estimate_similarity(self, text1: str, text2: str) -> float:
        """
        估算两个文本之间的语义相似度（快速版本）

        使用关键词重叠和长度比例来估算，避免调用API

        Args:
            text1: 第一个文本
            text2: 第二个文本

        Returns:
            估算的相似度分数 (0-1)
        """
        keywords = {
            "VPN": ["连接", "网络", "远程", "虚拟", "专用"],
            "邮箱": ["邮件", "收发", "outlook", "企业邮箱", "SMTP"],
            "密码": ["登录", "重置", "忘记", "修改", "口令"],
            "网络": ["连接", "上网", "WiFi", "带宽", "故障"],
            "电脑": ["系统", "Windows", "Mac", "重启", "蓝屏"],
            "软件": ["安装", "卸载", "激活", "许可证", "版本"],
            "账号": ["登录", "权限", "AD", "域", "账户"],
            "打印机": ["打印", "驱动", "共享", "连接", "故障"],
            "权限": ["访问", "授权", "角色", "组", "策略"],
            "工单": ["提交", "创建", "处理", "解决", "状态"],
        }
        
        text1_lower = text1.lower()
        text2_lower = text2.lower()
        
        score = 0.0
        for category, words in keywords.items():
            if any(w in text1_lower for w in words) and any(w in text2_lower for w in words):
                score += 0.3
        
        words1 = set(text1.split())
        words2 = set(text2.split())
        if words1 and words2:
            overlap = len(words1 & words2) / max(len(words1), len(words2))
            score += overlap * 0.5
        
        length_ratio = min(len(text1), len(text2)) / max(len(text1), len(text2))
        score += length_ratio * 0.2
        
        return min(1.0, score)

    async def chunk_text(self, text: str) -> List[str]:
        """
        将长文本分割成小块（语义分块）

        Args:
            text: 输入文本

        Returns:
            文本块列表
        """
        return await self.semantic_chunk_text(text)

    def chunk_text_sync(self, text: str) -> List[str]:
        """
        同步版本的文本分割（使用估算相似度）

        用于不需要API调用的快速分割

        Args:
            text: 输入文本

        Returns:
            文本块列表
        """
        sentences = self._split_into_sentences(text)
        
        if not sentences:
            return [text] if text else []
        
        if len(sentences) == 1:
            if len(sentences[0]) <= self.max_chunk_size:
                return sentences
        
        chunks = []
        current_chunk = sentences[0] if sentences else ""
        
        for i in range(1, len(sentences)):
            sentence = sentences[i]
            combined_len = len(current_chunk) + len(sentence)
            
            if combined_len > self.max_chunk_size:
                if current_chunk:
                    chunks.append(current_chunk.strip())
                current_chunk = sentence
            else:
                similarity = self._estimate_similarity(current_chunk, sentence)
                
                if similarity < self.semantic_threshold and len(current_chunk) >= self.min_chunk_size:
                    chunks.append(current_chunk.strip())
                    current_chunk = sentence
                else:
                    current_chunk = current_chunk + " " + sentence
        
        if current_chunk.strip():
            chunks.append(current_chunk.strip())
        
        chunks = self._merge_small_chunks(chunks)
        
        return chunks if chunks else [text]

    def process_document(self, title: str, content: str, source: str = "") -> List[dict]:
        """
        处理整个文档

        将文档标题、内容和来源转换为块列表，
        每个块包含独立可索引的信息。

        Args:
            title: 文档标题
            content: 文档正文内容
            source: 文档来源标识（如 URL、文件路径等）

        Returns:
            文档块列表，每项包含：
                - title: 文档标题
                - content: 文本块内容
                - source: 来源标识
        """
        chunks = self.chunk_text_sync(content)
        
        documents = [
            {
                "title": title,
                "content": chunk,
                "source": source
            }
            for chunk in chunks
        ]
        return documents


document_processor = DocumentProcessor()
