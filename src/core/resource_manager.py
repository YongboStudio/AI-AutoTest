"""资源管理器，负责扫描和索引项目资源"""
import os
import glob
from pathlib import Path
from typing import List, Optional, Dict
from functools import lru_cache

from .models import APIDocument, APISpec, KeywordLibrary, KeywordSpec
from .logger import LoggerManager
from .config import ResourceManagerConfig


class ResourceManager:
    """资源管理器"""
    
    def __init__(self, project_path: str, config: ResourceManagerConfig):
        self.project_path = Path(project_path).resolve()
        self.config = config
        self.logger = LoggerManager.get_logger("ResourceManager")
        
        # 资源索引
        self.api_documents: List[APIDocument] = []
        self.keyword_libraries: List[KeywordLibrary] = []
        self.api_index: Dict[str, APISpec] = {}
        self.keyword_index: Dict[str, KeywordSpec] = {}
        
        self.initialized = False
    
    def initialize(self) -> None:
        """初始化资源管理器，扫描项目目录"""
        if self.initialized:
            self.logger.warning("ResourceManager already initialized")
            return
        
        self.logger.info(f"Initializing ResourceManager for project: {self.project_path}")
        
        # 扫描API文档
        self.api_documents = self.scan_api_documents()
        self.logger.info(f"Found {len(self.api_documents)} API documents")
        
        # 扫描关键字库
        self.keyword_libraries = self.scan_keyword_libraries()
        self.logger.info(f"Found {len(self.keyword_libraries)} keyword libraries")
        
        # 构建索引
        self._build_api_index()
        self._build_keyword_index()
        
        self.initialized = True
        self.logger.info("ResourceManager initialized successfully")
    
    def scan_api_documents(self) -> List[APIDocument]:
        """扫描API文档（JSON/YAML/Markdown格式）"""
        from ..utils.parsers import parse_json_api, parse_yaml_api, parse_markdown_api
        
        api_docs = []
        
        for pattern in self.config.api_doc_patterns:
            # 使用glob扫描文件
            search_pattern = str(self.project_path / pattern)
            files = glob.glob(search_pattern, recursive=True)
            
            for file_path in files:
                # 验证文件路径
                if not self._validate_file_path(file_path):
                    self.logger.warning(f"Skipping file outside project: {file_path}")
                    continue
                
                # 确定文件格式并解析
                file_format = self._detect_api_format(file_path)
                if file_format:
                    endpoints = []
                    if file_format == 'json':
                        endpoints = parse_json_api(file_path)
                    elif file_format == 'yaml':
                        endpoints = parse_yaml_api(file_path)
                    elif file_format == 'markdown':
                        endpoints = parse_markdown_api(file_path)
                    
                    api_doc = APIDocument(
                        file_path=file_path,
                        format=file_format,
                        endpoints=endpoints
                    )
                    api_docs.append(api_doc)
                    self.logger.debug(f"Found API document: {file_path} with {len(endpoints)} endpoints")
        
        return api_docs
    
    def scan_keyword_libraries(self) -> List[KeywordLibrary]:
        """扫描关键字库（.robot和.py文件）"""
        from ..utils.parsers import parse_robot_keywords, parse_python_keywords
        
        keyword_libs = []
        
        for pattern in self.config.keyword_patterns:
            # 使用glob扫描文件
            search_pattern = str(self.project_path / pattern)
            files = glob.glob(search_pattern, recursive=True)
            
            for file_path in files:
                # 验证文件路径
                if not self._validate_file_path(file_path):
                    self.logger.warning(f"Skipping file outside project: {file_path}")
                    continue
                
                # 确定库类型并解析
                library_type = self._detect_library_type(file_path)
                if library_type:
                    keywords = []
                    if library_type == 'robot':
                        keywords = parse_robot_keywords(file_path)
                    elif library_type == 'python':
                        keywords = parse_python_keywords(file_path)
                    
                    keyword_lib = KeywordLibrary(
                        file_path=file_path,
                        library_type=library_type,
                        keywords=keywords
                    )
                    keyword_libs.append(keyword_lib)
                    self.logger.debug(f"Found keyword library: {file_path} with {len(keywords)} keywords")
        
        return keyword_libs
    
    def _validate_file_path(self, file_path: str) -> bool:
        """验证文件路径在项目目录内"""
        try:
            file_path_resolved = Path(file_path).resolve()
            return file_path_resolved.is_relative_to(self.project_path)
        except (ValueError, OSError):
            return False
    
    def _detect_api_format(self, file_path: str) -> Optional[str]:
        """检测API文档格式"""
        ext = Path(file_path).suffix.lower()
        if ext == '.json':
            return 'json'
        elif ext in ['.yaml', '.yml']:
            return 'yaml'
        elif ext == '.md':
            return 'markdown'
        return None
    
    def _detect_library_type(self, file_path: str) -> Optional[str]:
        """检测关键字库类型"""
        ext = Path(file_path).suffix.lower()
        if ext == '.robot':
            return 'robot'
        elif ext == '.py':
            return 'python'
        return None
    
    def _build_api_index(self) -> None:
        """构建API端点索引"""
        self.api_index.clear()
        for api_doc in self.api_documents:
            for endpoint in api_doc.endpoints:
                key = f"{endpoint.method}:{endpoint.endpoint}"
                self.api_index[key] = endpoint
        self.logger.info(f"Built API index with {len(self.api_index)} endpoints")
    
    def _build_keyword_index(self) -> None:
        """构建关键字索引"""
        self.keyword_index.clear()
        for keyword_lib in self.keyword_libraries:
            for keyword in keyword_lib.keywords:
                self.keyword_index[keyword.name] = keyword
        self.logger.info(f"Built keyword index with {len(self.keyword_index)} keywords")
    
    @lru_cache(maxsize=128)
    def get_api_by_endpoint(self, endpoint: str, method: str = "GET") -> Optional[APISpec]:
        """根据端点查询API规格"""
        key = f"{method}:{endpoint}"
        return self.api_index.get(key)
    
    @lru_cache(maxsize=256)
    def get_keyword_by_name(self, keyword_name: str) -> Optional[KeywordSpec]:
        """根据名称查询关键字规格"""
        return self.keyword_index.get(keyword_name)
    
    def get_all_keywords(self) -> List[KeywordSpec]:
        """获取所有可用关键字"""
        return list(self.keyword_index.values())
    
    def refresh(self) -> None:
        """清除缓存并重新扫描资源"""
        self.logger.info("Refreshing resource manager")
        
        # 清除缓存
        self.get_api_by_endpoint.cache_clear()
        self.get_keyword_by_name.cache_clear()
        
        # 重新初始化
        self.initialized = False
        self.initialize()
