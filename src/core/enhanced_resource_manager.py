"""增强的资源管理器，使用智能缓存和性能优化"""
import os
import glob
from pathlib import Path
from typing import List, Optional, Dict
from concurrent.futures import ThreadPoolExecutor, as_completed

from .models import APIDocument, APISpec, KeywordLibrary, KeywordSpec
from .logger import LoggerManager
from .config import ResourceManagerConfig
from .performance import SmartCache, smart_cache, PerformanceMonitor, timed


class EnhancedResourceManager:
    """增强的资源管理器，支持智能缓存和并行扫描"""
    
    def __init__(self, project_path: str, config: ResourceManagerConfig):
        self.project_path = Path(project_path).resolve()
        self.config = config
        self.logger = LoggerManager.get_logger("EnhancedResourceManager")
        
        # 智能缓存
        cache_ttl = getattr(config, 'cache_ttl', 3600)
        self.cache = SmartCache(max_size=1000, default_ttl=cache_ttl)
        
        # 性能监控
        self.monitor = PerformanceMonitor()
        
        # 资源索引
        self.api_documents: List[APIDocument] = []
        self.keyword_libraries: List[KeywordLibrary] = []
        self.api_index: Dict[str, APISpec] = {}
        self.keyword_index: Dict[str, KeywordSpec] = {}
        
        self.initialized = False
    
    @timed(metric_name='initialize')
    def initialize(self) -> None:
        """初始化资源管理器，扫描项目目录"""
        if self.initialized:
            self.logger.warning("EnhancedResourceManager already initialized")
            return
        
        self.logger.info(f"Initializing EnhancedResourceManager for project: {self.project_path}")
        
        # 并行扫描API文档和关键字库
        with ThreadPoolExecutor(max_workers=2) as executor:
            api_future = executor.submit(self.scan_api_documents)
            keyword_future = executor.submit(self.scan_keyword_libraries)
            
            self.api_documents = api_future.result()
            self.keyword_libraries = keyword_future.result()
        
        self.logger.info(f"Found {len(self.api_documents)} API documents")
        self.logger.info(f"Found {len(self.keyword_libraries)} keyword libraries")
        
        # 构建索引
        self._build_api_index()
        self._build_keyword_index()
        
        self.initialized = True
        self.logger.info("EnhancedResourceManager initialized successfully")
        
        # 记录性能指标
        self.monitor.record('initialize', 1)
    
    @timed(metric_name='scan_api_documents')
    def scan_api_documents(self) -> List[APIDocument]:
        """并行扫描API文档（JSON/YAML/Markdown格式）"""
        from ..utils.parsers import parse_json_api, parse_yaml_api, parse_markdown_api
        
        # 收集所有文件
        all_files = []
        for pattern in self.config.api_doc_patterns:
            search_pattern = str(self.project_path / pattern)
            files = glob.glob(search_pattern, recursive=True)
            all_files.extend(files)
        
        self.logger.info(f"Found {len(all_files)} potential API document files")
        
        # 并行解析文件
        api_docs = []
        
        with ThreadPoolExecutor(max_workers=4) as executor:
            futures = {}
            
            for file_path in all_files:
                # 验证文件路径
                if not self._validate_file_path(file_path):
                    self.logger.warning(f"Skipping file outside project: {file_path}")
                    continue
                
                # 确定文件格式
                file_format = self._detect_api_format(file_path)
                if file_format:
                    future = executor.submit(self._parse_api_file, file_path, file_format)
                    futures[future] = file_path
            
            # 收集结果
            for future in as_completed(futures):
                file_path = futures[future]
                try:
                    api_doc = future.result()
                    if api_doc:
                        api_docs.append(api_doc)
                        self.logger.debug(f"Parsed API document: {file_path}")
                except Exception as e:
                    self.logger.error(f"Failed to parse {file_path}: {e}")
        
        return api_docs
    
    def _parse_api_file(self, file_path: str, file_format: str) -> Optional[APIDocument]:
        """解析单个API文档文件"""
        from ..utils.parsers import parse_json_api, parse_yaml_api, parse_markdown_api
        
        try:
            endpoints = []
            if file_format == 'json':
                endpoints = parse_json_api(file_path)
            elif file_format == 'yaml':
                endpoints = parse_yaml_api(file_path)
            elif file_format == 'markdown':
                endpoints = parse_markdown_api(file_path)
            
            return APIDocument(
                file_path=file_path,
                format=file_format,
                endpoints=endpoints
            )
        except Exception as e:
            self.logger.error(f"Error parsing {file_path}: {e}")
            return None
    
    @timed(metric_name='scan_keyword_libraries')
    def scan_keyword_libraries(self) -> List[KeywordLibrary]:
        """并行扫描关键字库（.robot和.py文件）"""
        from ..utils.parsers import parse_robot_keywords, parse_python_keywords
        
        # 收集所有文件
        all_files = []
        for pattern in self.config.keyword_patterns:
            search_pattern = str(self.project_path / pattern)
            files = glob.glob(search_pattern, recursive=True)
            all_files.extend(files)
        
        self.logger.info(f"Found {len(all_files)} potential keyword library files")
        
        # 并行解析文件
        keyword_libs = []
        
        with ThreadPoolExecutor(max_workers=4) as executor:
            futures = {}
            
            for file_path in all_files:
                # 验证文件路径
                if not self._validate_file_path(file_path):
                    self.logger.warning(f"Skipping file outside project: {file_path}")
                    continue
                
                # 确定库类型
                library_type = self._detect_library_type(file_path)
                if library_type:
                    future = executor.submit(self._parse_keyword_file, file_path, library_type)
                    futures[future] = file_path
            
            # 收集结果
            for future in as_completed(futures):
                file_path = futures[future]
                try:
                    keyword_lib = future.result()
                    if keyword_lib:
                        keyword_libs.append(keyword_lib)
                        self.logger.debug(f"Parsed keyword library: {file_path}")
                except Exception as e:
                    self.logger.error(f"Failed to parse {file_path}: {e}")
        
        return keyword_libs
    
    def _parse_keyword_file(self, file_path: str, library_type: str) -> Optional[KeywordLibrary]:
        """解析单个关键字库文件"""
        from ..utils.parsers import parse_robot_keywords, parse_python_keywords
        
        try:
            keywords = []
            if library_type == 'robot':
                keywords = parse_robot_keywords(file_path)
            elif library_type == 'python':
                keywords = parse_python_keywords(file_path)
            
            return KeywordLibrary(
                file_path=file_path,
                library_type=library_type,
                keywords=keywords
            )
        except Exception as e:
            self.logger.error(f"Error parsing {file_path}: {e}")
            return None
    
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
    
    def get_api_by_endpoint(self, endpoint: str, method: str = "GET") -> Optional[APISpec]:
        """根据端点查询API规格（使用缓存）"""
        cache_key = f"api:{method}:{endpoint}"
        
        # 尝试从缓存获取
        cached = self.cache.get(cache_key)
        if cached is not None:
            return cached
        
        # 从索引查询
        key = f"{method}:{endpoint}"
        result = self.api_index.get(key)
        
        # 存入缓存
        if result:
            self.cache.set(cache_key, result)
        
        return result
    
    def get_keyword_by_name(self, keyword_name: str) -> Optional[KeywordSpec]:
        """根据名称查询关键字规格（使用缓存）"""
        cache_key = f"keyword:{keyword_name}"
        
        # 尝试从缓存获取
        cached = self.cache.get(cache_key)
        if cached is not None:
            return cached
        
        # 从索引查询
        result = self.keyword_index.get(keyword_name)
        
        # 存入缓存
        if result:
            self.cache.set(cache_key, result)
        
        return result
    
    def get_all_keywords(self) -> List[KeywordSpec]:
        """获取所有可用关键字（使用缓存）"""
        cache_key = "all_keywords"
        
        # 尝试从缓存获取
        cached = self.cache.get(cache_key)
        if cached is not None:
            return cached
        
        # 从索引获取
        result = list(self.keyword_index.values())
        
        # 存入缓存
        self.cache.set(cache_key, result)
        
        return result
    
    def refresh(self) -> None:
        """清除缓存并重新扫描资源"""
        self.logger.info("Refreshing enhanced resource manager")
        
        # 清除缓存
        self.cache.clear()
        
        # 重新初始化
        self.initialized = False
        self.initialize()
    
    def get_cache_stats(self) -> Dict:
        """获取缓存统计信息"""
        return self.cache.get_stats()
    
    def get_performance_stats(self) -> Dict:
        """获取性能统计信息"""
        return self.monitor.get_all_stats()
