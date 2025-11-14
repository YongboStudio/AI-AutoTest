"""示例修复策略插件"""
from typing import List
import re

from src.core.plugin_system import RepairStrategyPlugin
from src.core.models import FailureReport, ScriptPatch, ErrorType, RepairStrategy


class SmartRetryStrategyPlugin(RepairStrategyPlugin):
    """智能重试策略插件
    
    针对超时错误，自动增加超时时间
    """
    
    @property
    def plugin_name(self) -> str:
        return "智能重试策略"
    
    @property
    def plugin_version(self) -> str:
        return "1.0.0"
    
    @property
    def plugin_description(self) -> str:
        return "自动增加超时错误的超时值"
    
    @property
    def strategy_name(self) -> str:
        return "smart_retry"
    
    def can_handle(self, failure_report: FailureReport) -> bool:
        """判断是否可以处理该失败
        
        只处理超时错误
        """
        return failure_report.error_type == ErrorType.TIMEOUT_ERROR
    
    def generate_fix(self, failure_report: FailureReport, script_content: str,
                    available_keywords: List[str], available_apis: List[str]) -> ScriptPatch:
        """生成修复补丁
        
        查找超时参数并增加其值
        """
        lines = script_content.split('\n')
        failure_line = failure_report.failure_line
        
        if failure_line <= 0 or failure_line > len(lines):
            # 无效的行号，返回默认补丁
            return ScriptPatch(
                strategy=RepairStrategy.TIMEOUT_ADJUSTMENT,
                line_number=failure_line,
                old_content='',
                new_content='',
                explanation='无效的行号'
            )
        
        # 获取失败的行（转换为0-based索引）
        old_line = lines[failure_line - 1]
        
        # 查找超时参数（如 timeout=30）
        timeout_pattern = r'timeout\s*=\s*(\d+)'
        match = re.search(timeout_pattern, old_line, re.IGNORECASE)
        
        if match:
            old_timeout = int(match.group(1))
            new_timeout = old_timeout * 2  # 超时时间翻倍
            
            new_line = re.sub(
                timeout_pattern,
                f'timeout={new_timeout}',
                old_line,
                flags=re.IGNORECASE
            )
            
            explanation = f'将超时时间从 {old_timeout}秒 增加到 {new_timeout}秒'
        else:
            # 如果没有找到超时参数，尝试添加一个
            # 假设是关键字调用，在行尾添加超时参数
            new_line = old_line.rstrip() + '    timeout=60'
            explanation = '添加超时参数（60秒）'
        
        return ScriptPatch(
            strategy=RepairStrategy.TIMEOUT_ADJUSTMENT,
            line_number=failure_line,
            old_content=old_line,
            new_content=new_line,
            explanation=explanation
        )


class KeywordSuggestionStrategyPlugin(RepairStrategyPlugin):
    """关键字建议策略插件
    
    针对关键字错误，建议相似的可用关键字
    """
    
    @property
    def plugin_name(self) -> str:
        return "关键字建议策略"
    
    @property
    def plugin_version(self) -> str:
        return "1.0.0"
    
    @property
    def plugin_description(self) -> str:
        return "当关键字未找到时建议相似的关键字"
    
    @property
    def strategy_name(self) -> str:
        return "keyword_suggestion"
    
    def can_handle(self, failure_report: FailureReport) -> bool:
        """判断是否可以处理该失败
        
        只处理关键字错误
        """
        return failure_report.error_type == ErrorType.KEYWORD_ERROR
    
    def generate_fix(self, failure_report: FailureReport, script_content: str,
                    available_keywords: List[str], available_apis: List[str]) -> ScriptPatch:
        """生成修复补丁
        
        查找相似的关键字并替换
        """
        lines = script_content.split('\n')
        failure_line = failure_report.failure_line
        
        if failure_line <= 0 or failure_line > len(lines):
            return ScriptPatch(
                strategy=RepairStrategy.KEYWORD_REPLACEMENT,
                line_number=failure_line,
                old_content='',
                new_content='',
                explanation='无效的行号'
            )
        
        old_line = lines[failure_line - 1]
        
        # 提取失败的关键字名称
        failed_keyword = failure_report.failure_keyword
        if not failed_keyword:
            # 尝试从行中提取关键字（第一个非空白词）
            parts = old_line.strip().split()
            if parts:
                failed_keyword = parts[0]
        
        # 查找最相似的关键字
        best_match = self._find_similar_keyword(failed_keyword, available_keywords)
        
        if best_match:
            # 替换关键字
            new_line = old_line.replace(failed_keyword, best_match, 1)
            explanation = f'将 "{failed_keyword}" 替换为相似的关键字 "{best_match}"'
        else:
            # 没有找到相似的关键字
            new_line = old_line
            explanation = f'未找到与 "{failed_keyword}" 相似的关键字'
        
        return ScriptPatch(
            strategy=RepairStrategy.KEYWORD_REPLACEMENT,
            line_number=failure_line,
            old_content=old_line,
            new_content=new_line,
            explanation=explanation
        )
    
    def _find_similar_keyword(self, target: str, candidates: List[str]) -> str:
        """查找最相似的关键字
        
        使用简单的编辑距离算法
        """
        if not candidates:
            return ''
        
        def levenshtein_distance(s1: str, s2: str) -> int:
            """计算编辑距离"""
            if len(s1) < len(s2):
                return levenshtein_distance(s2, s1)
            
            if len(s2) == 0:
                return len(s1)
            
            previous_row = range(len(s2) + 1)
            for i, c1 in enumerate(s1):
                current_row = [i + 1]
                for j, c2 in enumerate(s2):
                    insertions = previous_row[j + 1] + 1
                    deletions = current_row[j] + 1
                    substitutions = previous_row[j] + (c1 != c2)
                    current_row.append(min(insertions, deletions, substitutions))
                previous_row = current_row
            
            return previous_row[-1]
        
        # 计算所有候选关键字的相似度
        similarities = []
        target_lower = target.lower()
        
        for candidate in candidates:
            candidate_lower = candidate.lower()
            distance = levenshtein_distance(target_lower, candidate_lower)
            # 归一化距离（0-1之间，越小越相似）
            max_len = max(len(target_lower), len(candidate_lower))
            similarity = 1 - (distance / max_len) if max_len > 0 else 0
            similarities.append((candidate, similarity))
        
        # 找到最相似的（相似度最高的）
        best = max(similarities, key=lambda x: x[1])
        
        # 只有相似度超过阈值才返回
        if best[1] > 0.6:
            return best[0]
        
        return ''
