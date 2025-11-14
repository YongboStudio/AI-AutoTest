"""解析器工具，用于解析API文档和关键字库"""
import json
import yaml
import re
from typing import List, Optional
from pathlib import Path

from ..core.models import APISpec, Parameter, KeywordSpec
from ..core.logger import LoggerManager


logger = LoggerManager.get_logger("Parsers")


def parse_json_api(file_path: str) -> List[APISpec]:
    """解析JSON格式API文档"""
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        api_specs = []
        
        # 支持多种JSON格式
        if isinstance(data, list):
            # 数组格式
            for item in data:
                spec = _parse_api_item(item)
                if spec:
                    api_specs.append(spec)
        elif isinstance(data, dict):
            # 对象格式
            if 'apis' in data or 'endpoints' in data:
                # 包含apis/endpoints字段
                items = data.get('apis', data.get('endpoints', []))
                for item in items:
                    spec = _parse_api_item(item)
                    if spec:
                        api_specs.append(spec)
            else:
                # 单个API定义
                spec = _parse_api_item(data)
                if spec:
                    api_specs.append(spec)
        
        logger.info(f"Parsed {len(api_specs)} APIs from JSON: {file_path}")
        return api_specs
        
    except Exception as e:
        logger.error(f"Error parsing JSON API document {file_path}: {e}")
        return []


def parse_yaml_api(file_path: str) -> List[APISpec]:
    """解析YAML格式API文档"""
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            data = yaml.safe_load(f)
        
        api_specs = []
        
        # 支持OpenAPI/Swagger格式
        if isinstance(data, dict) and 'paths' in data:
            # OpenAPI格式
            for path, methods in data['paths'].items():
                for method, spec_data in methods.items():
                    if method.upper() in ['GET', 'POST', 'PUT', 'DELETE', 'PATCH']:
                        spec = _parse_openapi_spec(path, method.upper(), spec_data)
                        if spec:
                            api_specs.append(spec)
        elif isinstance(data, list):
            # 数组格式
            for item in data:
                spec = _parse_api_item(item)
                if spec:
                    api_specs.append(spec)
        elif isinstance(data, dict):
            # 对象格式
            if 'apis' in data or 'endpoints' in data:
                items = data.get('apis', data.get('endpoints', []))
                for item in items:
                    spec = _parse_api_item(item)
                    if spec:
                        api_specs.append(spec)
            else:
                spec = _parse_api_item(data)
                if spec:
                    api_specs.append(spec)
        
        logger.info(f"Parsed {len(api_specs)} APIs from YAML: {file_path}")
        return api_specs
        
    except Exception as e:
        logger.error(f"Error parsing YAML API document {file_path}: {e}")
        return []


def parse_markdown_api(file_path: str) -> List[APISpec]:
    """解析Markdown格式API文档"""
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        api_specs = []
        
        # 使用正则表达式提取API定义
        # 匹配格式: ### GET /api/endpoint 或 ## POST /api/endpoint
        pattern = r'#{2,3}\s+(GET|POST|PUT|DELETE|PATCH)\s+(/[^\s\n]+)'
        matches = re.finditer(pattern, content, re.IGNORECASE)
        
        for match in matches:
            method = match.group(1).upper()
            endpoint = match.group(2)
            
            # 提取该API的描述（下一段文本）
            start_pos = match.end()
            next_header = re.search(r'\n#{1,3}\s+', content[start_pos:])
            end_pos = start_pos + next_header.start() if next_header else len(content)
            description = content[start_pos:end_pos].strip()
            
            # 提取参数（查找参数表格或列表）
            parameters = _extract_parameters_from_markdown(description)
            
            spec = APISpec(
                endpoint=endpoint,
                method=method,
                parameters=parameters,
                description=description[:200]  # 限制描述长度
            )
            api_specs.append(spec)
        
        logger.info(f"Parsed {len(api_specs)} APIs from Markdown: {file_path}")
        return api_specs
        
    except Exception as e:
        logger.error(f"Error parsing Markdown API document {file_path}: {e}")
        return []


def _parse_api_item(item: dict) -> Optional[APISpec]:
    """解析单个API项"""
    try:
        endpoint = item.get('endpoint') or item.get('path') or item.get('url')
        method = item.get('method', 'GET').upper()
        
        if not endpoint:
            return None
        
        # 解析参数
        parameters = []
        params_data = item.get('parameters', item.get('params', []))
        for param in params_data:
            if isinstance(param, dict):
                parameters.append(Parameter(
                    name=param.get('name', ''),
                    type=param.get('type', 'string'),
                    required=param.get('required', False),
                    description=param.get('description', '')
                ))
        
        return APISpec(
            endpoint=endpoint,
            method=method,
            parameters=parameters,
            response_schema=item.get('response', item.get('responses', {})),
            description=item.get('description', '')
        )
    except Exception as e:
        logger.error(f"Error parsing API item: {e}")
        return None


def _parse_openapi_spec(path: str, method: str, spec_data: dict) -> Optional[APISpec]:
    """解析OpenAPI格式的API规格"""
    try:
        parameters = []
        
        # 解析参数
        params_data = spec_data.get('parameters', [])
        for param in params_data:
            parameters.append(Parameter(
                name=param.get('name', ''),
                type=param.get('schema', {}).get('type', 'string'),
                required=param.get('required', False),
                description=param.get('description', '')
            ))
        
        # 解析请求体参数
        request_body = spec_data.get('requestBody', {})
        if request_body:
            content = request_body.get('content', {})
            for content_type, content_data in content.items():
                schema = content_data.get('schema', {})
                properties = schema.get('properties', {})
                required_fields = schema.get('required', [])
                
                for prop_name, prop_data in properties.items():
                    parameters.append(Parameter(
                        name=prop_name,
                        type=prop_data.get('type', 'string'),
                        required=prop_name in required_fields,
                        description=prop_data.get('description', '')
                    ))
        
        return APISpec(
            endpoint=path,
            method=method,
            parameters=parameters,
            response_schema=spec_data.get('responses', {}),
            description=spec_data.get('summary', spec_data.get('description', ''))
        )
    except Exception as e:
        logger.error(f"Error parsing OpenAPI spec: {e}")
        return None


def _extract_parameters_from_markdown(text: str) -> List[Parameter]:
    """从Markdown文本中提取参数"""
    parameters = []
    
    # 查找参数列表（- param_name: description）
    param_pattern = r'-\s+`?(\w+)`?\s*[:\-]\s*(.+?)(?=\n-|\n\n|$)'
    matches = re.finditer(param_pattern, text, re.MULTILINE)
    
    for match in matches:
        param_name = match.group(1)
        description = match.group(2).strip()
        
        # 判断是否必需
        required = 'required' in description.lower() or '必需' in description
        
        parameters.append(Parameter(
            name=param_name,
            type='string',
            required=required,
            description=description
        ))
    
    return parameters


def parse_robot_keywords(file_path: str) -> List[KeywordSpec]:
    """解析Robot Framework关键字文件"""
    try:
        # 使用robot.parsing模块解析
        from robot.parsing import get_model
        
        model = get_model(file_path)
        keywords = []
        
        # 提取关键字定义
        for item in model.sections:
            if hasattr(item, 'header') and 'keyword' in item.header.name.lower():
                for kw in item.body:
                    if hasattr(kw, 'name'):
                        # 提取参数
                        args = []
                        if hasattr(kw, 'args'):
                            args = [str(arg) for arg in kw.args]
                        
                        # 提取文档
                        doc = ""
                        if hasattr(kw, 'doc'):
                            doc = str(kw.doc)
                        
                        keywords.append(KeywordSpec(
                            name=str(kw.name),
                            arguments=args,
                            documentation=doc,
                            source_file=file_path
                        ))
        
        logger.info(f"Parsed {len(keywords)} keywords from Robot file: {file_path}")
        return keywords
        
    except ImportError:
        logger.warning("robot.parsing not available, using fallback parser")
        return _parse_robot_keywords_fallback(file_path)
    except Exception as e:
        logger.error(f"Error parsing Robot keywords {file_path}: {e}")
        return []


def _parse_robot_keywords_fallback(file_path: str) -> List[KeywordSpec]:
    """Robot关键字解析的后备方案"""
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        keywords = []
        in_keywords_section = False
        
        for line in content.split('\n'):
            line = line.strip()
            
            # 检测关键字部分
            if line.startswith('***') and 'keyword' in line.lower():
                in_keywords_section = True
                continue
            elif line.startswith('***'):
                in_keywords_section = False
                continue
            
            # 提取关键字定义
            if in_keywords_section and line and not line.startswith('#'):
                # 关键字定义通常不以空格开头
                if not line.startswith(' ') and not line.startswith('\t'):
                    keyword_name = line
                    keywords.append(KeywordSpec(
                        name=keyword_name,
                        arguments=[],
                        documentation="",
                        source_file=file_path
                    ))
        
        logger.info(f"Parsed {len(keywords)} keywords from Robot file (fallback): {file_path}")
        return keywords
        
    except Exception as e:
        logger.error(f"Error in fallback Robot parser {file_path}: {e}")
        return []


def parse_python_keywords(file_path: str) -> List[KeywordSpec]:
    """解析Python关键字文件"""
    try:
        import ast
        
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        tree = ast.parse(content)
        keywords = []
        
        # 遍历所有函数定义
        for node in ast.walk(tree):
            if isinstance(node, ast.FunctionDef):
                # 提取函数名
                func_name = node.name
                
                # 提取参数
                args = [arg.arg for arg in node.args.args if arg.arg != 'self']
                
                # 提取文档字符串
                doc = ast.get_docstring(node) or ""
                
                keywords.append(KeywordSpec(
                    name=func_name,
                    arguments=args,
                    documentation=doc,
                    source_file=file_path
                ))
        
        logger.info(f"Parsed {len(keywords)} keywords from Python file: {file_path}")
        return keywords
        
    except Exception as e:
        logger.error(f"Error parsing Python keywords {file_path}: {e}")
        return []
