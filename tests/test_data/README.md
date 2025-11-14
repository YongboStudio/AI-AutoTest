# 测试数据说明

本目录包含用于集成测试和端到端测试的示例数据。

## 目录结构

```
test_data/
├── testcases/    # 手工测试案例
│   ├── login_test.txt    # 登录功能测试案例
│   ├── search_test.txt   # 搜索功能测试案例
│   └── api_test.txt      # API测试案例
├── api_docs/             # API文档
│   ├── user_api.json     # 用户API文档（JSON格式）
│   └── product_api.yaml  # 商品API文档（YAML格式）
├── keywords/             # 关键字库
│   ├── api_keywords.py   # API测试关键字（Python）
│   └── web_keywords.robot # Web测试关键字（Robot Framework）
└── robot_scripts/        # 示例Robot脚本
    └── sample_test.robot # 示例测试脚本

```

## 手工测试案例

### login_test.txt
测试用户登录功能，包含：
- 打开登录页面
- 输入用户名和密码
- 点击登录按钮
- 验证登录成功

### search_test.txt
测试商品搜索功能，包含：
- 打开首页
- 输入搜索关键词
- 点击搜索按钮
- 验证搜索结果

### api_test.txt
测试用户信息查询API，包含：
- 发送GET请求
- 验证响应状态码
- 验证响应数据

## API文档

### user_api.json
用户相关API文档，包含：
- POST /api/login - 用户登录
- GET /api/users/{user_id} - 获取用户信息

### product_api.yaml
商品相关API文档，包含：
- GET /api/products/search - 搜索商品
- GET /api/products/{product_id} - 获取商品详情

## 关键字库

### api_keywords.py
API测试关键字库，提供以下关键字：
- Set Base URL - 设置API基础URL
- Send GET Request - 发送GET请求
- Send POST Request - 发送POST请求
- Verify Response Status Code - 验证响应状态码
- Verify Response Contains Field - 验证响应包含字段
- Verify Response Field Value - 验证响应字段值

### web_keywords.robot
Web自动化测试关键字库，提供以下关键字：
- Open Login Page - 打开登录页面
- Input Username - 输入用户名
- Input Password - 输入密码
- Click Login Button - 点击登录按钮
- Verify Welcome Message - 验证欢迎消息
- Open Home Page - 打开首页
- Input Search Keyword - 输入搜索关键词
- Click Search Button - 点击搜索按钮
- Verify Search Results - 验证搜索结果

## 使用方法

### 在测试中使用

```python
# 加载手工测试案例
test_case_path = "tests/test_data/testcases/login_test.txt"
with open(test_case_path, 'r', encoding='utf-8') as f:
    test_case = f.read()

# 使用ResourceManager扫描资源
from src.core.resource_manager import ResourceManager
from src.core.config import ResourceManagerConfig

resource_manager = ResourceManager(
    "tests/test_data",
    ResourceManagerConfig()
)
resource_manager.initialize()

# 获取API文档和关键字
api_docs = resource_manager.api_documents
keywords = resource_manager.get_all_keywords()
```

### 运行端到端测试

```bash
# 运行所有端到端测试
python -m pytest tests/test_end_to_end.py -v

# 运行真实数据测试
python -m pytest tests/test_end_to_end.py::TestEndToEndWithRealData -v

# 运行错误处理测试
python -m pytest tests/test_error_handling_retry.py -v
```

## 扩展测试数据

如需添加更多测试数据：

1. **添加手工测试案例**：在 `testcases/` 目录下创建新的 `.txt` 文件
2. **添加API文档**：在 `api_docs/` 目录下创建 `.json` 或 `.yaml` 文件
3. **添加关键字库**：在 `keywords/` 目录下创建 `.robot` 或 `.py` 文件
4. **添加示例脚本**：在 `robot_scripts/` 目录下创建 `.robot` 文件

## 注意事项

- 所有文本文件使用UTF-8编码
- API文档遵循OpenAPI 3.0规范
- Robot Framework关键字库遵循标准格式
- Python关键字库使用 `@keyword` 装饰器标记关键字
