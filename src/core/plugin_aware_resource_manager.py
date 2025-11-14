"""支持插件的资源管理器"""
from typing import List, Optional
from pathlib import Path

from .enhanced_resource_manager import EnhancedResourceManager
from .models import APIDocument, APISpec, KeywordLibrary, KeywordSpec
from .config import ResourceManagerConfig
from .plugin_system import PluginRegistry, get_plugin_registry
from .logger import LoggerManager


class PluginAwareResourceManager(EnhancedResourceManager):
    """支持插件的资源管理器，可以使用自定义解析器"""
    
    def __init__(self, project_path: str, config: ResourceManagerConfig,
                 plugin_registry: Optional[PluginRegistry] = None):
        super().__init__(project_path, config)
        
        self.plugin_registry = plugin_registry or get_plugin_registry()
        self.logger = LoggerManager.get_logger("PluginAwareResourceManager")
        
        self.logger.info("PluginAwareResourceManager initialized with plugin support")
    
    def _parse_api_file(self, file_path: str, file_format: str) -> Optional[APIDocument]:
        """解析单个API文档文件（支持插件）"""
        # 首先尝试使用插件解析器
        ext = Path(file_path).suffix.lower()
        parser = self.plugin_registry.get_parser_by_extension(ext)
        
        if parser:
            try:
                self.logger.debug(f"Using plugin parser for {file_path}")
                endpoints = parser.parse_api_document(file_path)
                
                return APIDocument(
                    file_path=file_path,
                    format=file_format,
                    endpoints=endpoints
                )
            except Exception as e:
                self.logger.error(f"Plugin parser failed for {file_path}: {e}")
                # 继续使用默认解析器
        
        # 使用默认解析器
        return super()._parse_api_file(file_path, file_format)
    
    def _parse_keyword_file(self, file_path: str, library_type: str) -> Optional[KeywordLibrary]:
        """解析单个关键字库文件（支持插件）"""
        # 首先尝试使用插件解析器
        ext = Path(file_path).suffix.lower()
        parser = self.plugin_registry.get_parser_by_extension(ext)
        
        if parser:
            try:
                self.logger.debug(f"Using plugin parser for {file_path}")
                keywords = parser.parse_keyword_library(file_path)
                
                return KeywordLibrary(
                    file_path=file_path,
                    library_type=library_type,
                    keywords=keywords
                )
            except Exception as e:
                self.logger.error(f"Plugin parser failed for {file_path}: {e}")
                # 继续使用默认解析器
        
        # 使用默认解析器
        return super()._parse_keyword_file(file_path, library_type)
    
    def get_available_parsers(self) -> List[dict]:
        """获取所有可用的解析器（包括插件）"""
        return self.plugin_registry.list_parsers()
