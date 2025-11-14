"""
API测试关键字库

提供HTTP请求和响应验证相关的关键字
"""

import requests
import json
from robot.api.deco import keyword
from typing import Dict, Any, Optional


class APIKeywords:
    """API测试关键字类"""
    
    ROBOT_LIBRARY_SCOPE = 'GLOBAL'
    ROBOT_LIBRARY_VERSION = '1.0.0'
    
    def __init__(self):
        self.base_url = ""
        self.session = requests.Session()
        self.last_response = None
        self.timeout = 30
    
    @keyword("Set Base URL")
    def set_base_url(self, url: str):
        """
        设置API基础URL
        
        参数:
            url: API基础URL，例如 http://api.example.com
        
        示例:
            | Set Base URL | http://api.example.com |
        """
        self.base_url = url.rstrip('/')
        return self.base_url
    
    @keyword("Set Request Timeout")
    def set_request_timeout(self, timeout: int):
        """
        设置请求超时时间（秒）
        
        参数:
            timeout: 超时时间（秒）
        
        示例:
            | Set Request Timeout | 60 |
        """
        self.timeout = int(timeout)
    
    @keyword("Send GET Request")
    def send_get_request(self, endpoint: str, params: Optional[Dict] = None, headers: Optional[Dict] = None):
        """
        发送GET请求
        
        参数:
            endpoint: API端点，例如 /api/users/123
            params: 查询参数（可选）
            headers: 请求头（可选）
        
        返回:
            响应对象
        
        示例:
            | ${response}= | Send GET Request | /api/users/123 |
            | ${response}= | Send GET Request | /api/products/search | params={'keyword': '手机'} |
        """
        url = f"{self.base_url}{endpoint}"
        
        if headers is None:
            headers = {}
        headers.setdefault('Content-Type', 'application/json')
        
        try:
            self.last_response = self.session.get(
                url,
                params=params,
                headers=headers,
                timeout=self.timeout
            )
            return self.last_response
        except requests.exceptions.RequestException as e:
            raise AssertionError(f"GET请求失败: {str(e)}")
    
    @keyword("Send POST Request")
    def send_post_request(self, endpoint: str, data: Optional[Dict] = None, headers: Optional[Dict] = None):
        """
        发送POST请求
        
        参数:
            endpoint: API端点，例如 /api/products
            data: 请求体数据（字典或JSON字符串）
            headers: 请求头（可选）
        
        返回:
            响应对象
        
        示例:
            | ${data}= | Create Dictionary | name=iPhone 15 | price=5999 |
            | ${response}= | Send POST Request | /api/products | ${data} |
        """
        url = f"{self.base_url}{endpoint}"
        
        if headers is None:
            headers = {}
        headers.setdefault('Content-Type', 'application/json')
        
        # 如果data是字符串，尝试解析为JSON
        if isinstance(data, str):
            try:
                data = json.loads(data)
            except json.JSONDecodeError:
                pass
        
        try:
            self.last_response = self.session.post(
                url,
                json=data,
                headers=headers,
                timeout=self.timeout
            )
            return self.last_response
        except requests.exceptions.RequestException as e:
            raise AssertionError(f"POST请求失败: {str(e)}")
    
    @keyword("Send PUT Request")
    def send_put_request(self, endpoint: str, data: Optional[Dict] = None, headers: Optional[Dict] = None):
        """
        发送PUT请求
        
        参数:
            endpoint: API端点
            data: 请求体数据
            headers: 请求头（可选）
        
        返回:
            响应对象
        
        示例:
            | ${data}= | Create Dictionary | price=6999 |
            | ${response}= | Send PUT Request | /api/products/1001 | ${data} |
        """
        url = f"{self.base_url}{endpoint}"
        
        if headers is None:
            headers = {}
        headers.setdefault('Content-Type', 'application/json')
        
        if isinstance(data, str):
            try:
                data = json.loads(data)
            except json.JSONDecodeError:
                pass
        
        try:
            self.last_response = self.session.put(
                url,
                json=data,
                headers=headers,
                timeout=self.timeout
            )
            return self.last_response
        except requests.exceptions.RequestException as e:
            raise AssertionError(f"PUT请求失败: {str(e)}")
    
    @keyword("Verify Response Status Code")
    def verify_response_status_code(self, expected_status: int, response=None):
        """
        验证响应状态码
        
        参数:
            expected_status: 期望的状态码
            response: 响应对象（可选，默认使用最后一次请求的响应）
        
        示例:
            | Verify Response Status Code | 200 |
            | Verify Response Status Code | 201 | ${response} |
        """
        if response is None:
            response = self.last_response
        
        if response is None:
            raise AssertionError("没有可用的响应对象")
        
        actual_status = response.status_code
        expected_status = int(expected_status)
        
        if actual_status != expected_status:
            raise AssertionError(
                f"状态码不匹配: 期望 {expected_status}, 实际 {actual_status}\n"
                f"响应内容: {response.text}"
            )
    
    @keyword("Verify Response Contains Field")
    def verify_response_contains_field(self, field_name: str, response=None):
        """
        验证响应包含指定字段
        
        参数:
            field_name: 字段名称（支持嵌套，使用点号分隔，如 'data.user.name'）
            response: 响应对象（可选）
        
        示例:
            | Verify Response Contains Field | user_id |
            | Verify Response Contains Field | data.username |
        """
        if response is None:
            response = self.last_response
        
        if response is None:
            raise AssertionError("没有可用的响应对象")
        
        try:
            data = response.json()
        except json.JSONDecodeError:
            raise AssertionError(f"响应不是有效的JSON: {response.text}")
        
        # 支持嵌套字段查询
        fields = field_name.split('.')
        current = data
        
        for field in fields:
            if not isinstance(current, dict) or field not in current:
                raise AssertionError(
                    f"响应中不包含字段 '{field_name}'\n"
                    f"响应内容: {json.dumps(data, ensure_ascii=False, indent=2)}"
                )
            current = current[field]
    
    @keyword("Verify Response Field Value")
    def verify_response_field_value(self, field_name: str, expected_value: Any, response=None):
        """
        验证响应字段的值
        
        参数:
            field_name: 字段名称（支持嵌套）
            expected_value: 期望的值
            response: 响应对象（可选）
        
        示例:
            | Verify Response Field Value | user_id | 12345 |
            | Verify Response Field Value | data.username | john_doe |
        """
        if response is None:
            response = self.last_response
        
        if response is None:
            raise AssertionError("没有可用的响应对象")
        
        try:
            data = response.json()
        except json.JSONDecodeError:
            raise AssertionError(f"响应不是有效的JSON: {response.text}")
        
        # 支持嵌套字段查询
        fields = field_name.split('.')
        current = data
        
        for field in fields:
            if not isinstance(current, dict) or field not in current:
                raise AssertionError(f"响应中不包含字段 '{field_name}'")
            current = current[field]
        
        actual_value = current
        
        # 类型转换
        if isinstance(expected_value, str) and expected_value.isdigit():
            expected_value = int(expected_value)
        
        if actual_value != expected_value:
            raise AssertionError(
                f"字段 '{field_name}' 的值不匹配:\n"
                f"期望: {expected_value} ({type(expected_value).__name__})\n"
                f"实际: {actual_value} ({type(actual_value).__name__})"
            )
    
    @keyword("Extract Response Field")
    def extract_response_field(self, field_name: str, response=None):
        """
        提取响应中的字段值
        
        参数:
            field_name: 字段名称（支持嵌套）
            response: 响应对象（可选）
        
        返回:
            字段值
        
        示例:
            | ${user_id}= | Extract Response Field | user_id |
            | ${username}= | Extract Response Field | data.username |
        """
        if response is None:
            response = self.last_response
        
        if response is None:
            raise AssertionError("没有可用的响应对象")
        
        try:
            data = response.json()
        except json.JSONDecodeError:
            raise AssertionError(f"响应不是有效的JSON: {response.text}")
        
        fields = field_name.split('.')
        current = data
        
        for field in fields:
            if not isinstance(current, dict) or field not in current:
                raise AssertionError(f"响应中不包含字段 '{field_name}'")
            current = current[field]
        
        return current
    
    @keyword("Get Response JSON")
    def get_response_json(self, response=None):
        """
        获取响应的JSON数据
        
        参数:
            response: 响应对象（可选）
        
        返回:
            JSON数据（字典）
        
        示例:
            | ${json}= | Get Response JSON |
        """
        if response is None:
            response = self.last_response
        
        if response is None:
            raise AssertionError("没有可用的响应对象")
        
        try:
            return response.json()
        except json.JSONDecodeError:
            raise AssertionError(f"响应不是有效的JSON: {response.text}")
    
    @keyword("Log Response")
    def log_response(self, response=None):
        """
        记录响应信息到日志
        
        参数:
            response: 响应对象（可选）
        
        示例:
            | Log Response |
        """
        if response is None:
            response = self.last_response
        
        if response is None:
            print("没有可用的响应对象")
            return
        
        print(f"状态码: {response.status_code}")
        print(f"响应头: {dict(response.headers)}")
        
        try:
            json_data = response.json()
            print(f"响应体: {json.dumps(json_data, ensure_ascii=False, indent=2)}")
        except json.JSONDecodeError:
            print(f"响应体: {response.text}")
