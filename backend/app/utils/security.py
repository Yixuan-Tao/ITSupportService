"""
安全过滤工具模块

提供输入脱敏和输出审查功能：
- 使用 Presidio 检测和脱敏敏感信息
- 支持多种敏感信息类型识别
- 输出内容合规审查
- 敏感信息替换和掩码处理
"""

import re
from typing import List, Dict, Any, Optional
from presidio_analyzer import AnalyzerEngine, RecognizerResult
from presidio_anonymizer import AnonymizerEngine


class SecurityFilter:
    """
    安全过滤服务
    
    负责：
    - 检测输入中的敏感信息
    - 对敏感信息进行脱敏处理
    - 审查输出内容的合规性
    """
    
    def __init__(self):
        self.analyzer = AnalyzerEngine()
        self.anonymizer = AnonymizerEngine()
        self._sensitive_patterns = {
            'phone': re.compile(r'1[3-9]\d{9}'),
            'email': re.compile(r'[\w\.-]+@[\w\.-]+\.\w+'),
            'id_card': re.compile(r'\d{17}[\dXx]|\d{15}'),
            'ip_address': re.compile(r'\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}'),
            'url': re.compile(r'https?://[\w\.-]+(?:/[\w\.-]*)*'),
            'jira_key': re.compile(r'[A-Z]+-\d+')
        }
    
    def detect_sensitive_info(self, text: str) -> List[Dict[str, Any]]:
        """
        检测文本中的敏感信息
        
        Args:
            text: 待检测的文本
        
        Returns:
            检测到的敏感信息列表，包含类型、位置和置信度
        """
        results = self.analyzer.analyze(
            text=text,
            entities=['PERSON', 'EMAIL_ADDRESS', 'PHONE_NUMBER', 'CREDIT_CARD', 'IP_ADDRESS'],
            language='zh'
        )
        
        detected = []
        for result in results:
            detected.append({
                'entity_type': result.entity_type,
                'start': result.start,
                'end': result.end,
                'score': result.score,
                'value': text[result.start:result.end]
            })
        
        for pattern_name, pattern in self._sensitive_patterns.items():
            for match in pattern.finditer(text):
                detected.append({
                    'entity_type': pattern_name.upper(),
                    'start': match.start(),
                    'end': match.end(),
                    'score': 0.9,
                    'value': match.group()
                })
        
        return detected
    
    def anonymize_text(self, text: str, replacement_char: str = '*') -> str:
        """
        对文本中的敏感信息进行脱敏处理
        
        Args:
            text: 待脱敏的文本
            replacement_char: 替换字符（默认为 *）
        
        Returns:
            脱敏后的文本
        """
        sensitive_info = self.detect_sensitive_info(text)
        
        for info in sensitive_info:
            value = info['value']
            masked = replacement_char * len(value)
            text = text[:info['start']] + masked + text[info['end']:]
        
        return text
    
    def sanitize_input(self, text: str) -> Dict[str, Any]:
        """
        清理用户输入
        
        Args:
            text: 用户输入文本
        
        Returns:
            包含清理后文本和检测结果的字典
        """
        sensitive_info = self.detect_sensitive_info(text)
        sanitized_text = self.anonymize_text(text)
        
        return {
            'sanitized_text': sanitized_text,
            'sensitive_detected': len(sensitive_info) > 0,
            'sensitive_info': sensitive_info
        }
    
    def validate_output(self, text: str) -> Dict[str, Any]:
        """
        验证输出内容的合规性
        
        Args:
            text: 待验证的输出文本
        
        Returns:
            验证结果，包含是否合规和违规信息
        """
        violations = []
        
        blacklist_patterns = [
            (r'(?i)密码|password|secret|密钥|token', '包含敏感关键词'),
            (r'(?i)攻击|入侵|破解|漏洞| exploit', '包含攻击相关词汇'),
            (r'(?i)非法|违法|违规|色情|暴力', '包含违规内容')
        ]
        
        for pattern, reason in blacklist_patterns:
            if re.search(pattern, text):
                violations.append(reason)
        
        sensitive_info = self.detect_sensitive_info(text)
        if sensitive_info:
            violations.append(f'包含敏感信息: {[info["entity_type"] for info in sensitive_info]}')
        
        return {
            'is_valid': len(violations) == 0,
            'violations': violations,
            'sensitive_info': sensitive_info
        }
    
    def mask_email(self, email: str) -> str:
        """脱敏邮箱地址"""
        match = self._sensitive_patterns['email'].match(email)
        if match:
            local, domain = email.split('@')
            masked_local = local[0] + '*' * (len(local) - 1)
            return f'{masked_local}@{domain}'
        return email
    
    def mask_phone(self, phone: str) -> str:
        """脱敏手机号码"""
        match = self._sensitive_patterns['phone'].match(phone)
        if match:
            return phone[:3] + '*' * 4 + phone[-4:]
        return phone


security_filter = SecurityFilter()