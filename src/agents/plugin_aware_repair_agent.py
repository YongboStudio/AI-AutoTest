"""支持插件的修复Agent"""
from typing import Optional, List

from .repair_agent import RepairAgent
from ..core.models import Task, TaskResult, FailureReport, ScriptPatch, RepairStrategy
from ..core.config import SystemConfig
from ..core.ai_client import AIModelClient
from ..core.resource_manager import ResourceManager
from ..core.plugin_system import PluginRegistry, get_plugin_registry
from ..core.logger import LoggerManager


class PluginAwareRepairAgent(RepairAgent):
    """支持插件的修复Agent，可以使用自定义修复策略"""
    
    def __init__(self, config: SystemConfig, ai_client: AIModelClient,
                 resource_manager: ResourceManager,
                 plugin_registry: Optional[PluginRegistry] = None):
        super().__init__(config, ai_client, resource_manager)
        
        self.plugin_registry = plugin_registry or get_plugin_registry()
        self.logger = LoggerManager.get_logger("PluginAwareRepairAgent")
        
        self.logger.info("PluginAwareRepairAgent initialized with plugin support")
    
    def generate_fix(self, failure_report: FailureReport, script_content: str,
                    strategy: RepairStrategy) -> ScriptPatch:
        """生成修复方案（支持插件策略）"""
        # 首先尝试使用插件策略
        plugin_strategy = self.plugin_registry.get_strategy_for_failure(failure_report)
        
        if plugin_strategy:
            try:
                self.logger.info(f"Using plugin strategy: {plugin_strategy.strategy_name}")
                
                # 获取可用资源
                available_keywords = [kw.name for kw in self.resource_manager.get_all_keywords()]
                available_apis = [f"{api.method} {api.endpoint}" 
                                for api_doc in self.resource_manager.api_documents 
                                for api in api_doc.endpoints]
                
                # 使用插件生成修复
                patch = plugin_strategy.generate_fix(
                    failure_report,
                    script_content,
                    available_keywords,
                    available_apis
                )
                
                self.logger.info(f"Plugin strategy generated fix: {patch.explanation}")
                return patch
                
            except Exception as e:
                self.logger.error(f"Plugin strategy failed: {e}")
                # 继续使用默认策略
        
        # 使用默认策略
        return super().generate_fix(failure_report, script_content, strategy)
    
    def get_available_strategies(self) -> List[dict]:
        """获取所有可用的修复策略（包括插件）"""
        return self.plugin_registry.list_strategies()
