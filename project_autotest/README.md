# Robot Test Automation Agent - 示例项目

这是一个完整的示例项目，展示如何使用Robot Test Automation Agent系统。

## 项目结构

```
project_autotest/
├── README.md                          # 本文件
├── config.yaml                        # 项目配置文件
├── run_example.py                     # 运行脚本
├── run_example.bat                    # Windows运行脚本
├── run_example.sh                     # Linux/Mac运行脚本
├── testcases/                 # 手工测试案例
│   ├── 01_user_login_test.txt        # 用户登录测试
│   ├── 02_product_search_test.txt    # 商品搜索测试
│   ├── 03_user_registration_test.txt # 用户注册测试
│   ├── 04_api_user_query_test.txt    # API用户查询测试
│   └── 05_api_product_create_test.txt # API商品创建测试
├── autocase/                          # 生成的Robot脚本
├── api_docs/                          # API文档
│   ├── user_api.json                 # 用户API文档（JSON格式）
│   ├── product_api.yaml              # 商品API文档（YAML格式）
│   └── order_api.md                  # 订单API文档（Markdown格式）
├── keywords/                          # 关键字库
│   ├── python/                       # Python自定义关键字
│   ├── robot/                        # RobotFramework自定义关键字
│   └── common.robot                  # 汇总关键字，用于引用所有python和robot自定义关键字
├── resources/                         # 资源文件
│   └── variables.robot               # 变量定义
├── output/                            # 输出目录（自动生成）
│   ├── reports/                      # 执行报告
│   └── logs/                         # 执行日志
└── expected/                  # 预期输出示例
    ├── outputs/example_generated_script.robot # 示例生成的脚本
    ├── outputs/example_report.json           # 示例JSON报告
    └── outputs/example_report.html           # 示例HTML报告
```

## 快速开始

### 1. 配置环境

```bash
# 设置AI模型API Key
export AI_MODEL_API_KEY=your_api_key_here

# 或在Windows上
set AI_MODEL_API_KEY=your_api_key_here
```

### 2. 运行示例

#### 方式1: 使用Python脚本

```bash
python run_example.py
```

#### 方式2: 使用Shell脚本（Linux/Mac）

```bash
chmod +x run_example.sh
./run_example.sh
```

#### 方式3: 使用批处理脚本（Windows）

```cmd
run_example.bat
```

#### 方式4: 手动运行单个测试案例

```bash
# 从项目根目录运行
python main.py --config project_autotest/config.yaml --test-case project_autotest/testcases/01_user_login_test.txt
```

## 测试案例说明

### 01_user_login_test.txt - 用户登录测试
测试用户登录功能，包括：
- 打开登录页面
- 输入用户名和密码
- 点击登录按钮
- 验证登录成功

**涉及的关键字**: Open Login Page, Input Username, Input Password, Click Login Button, Verify Welcome Message

**涉及的API**: 无

### 02_product_search_test.txt - 商品搜索测试
测试商品搜索功能，包括：
- 打开首页
- 输入搜索关键词
- 点击搜索按钮
- 验证搜索结果

**涉及的关键字**: Open Home Page, Input Search Keyword, Click Search Button, Verify Search Results

**涉及的API**: GET /api/products/search

### 03_user_registration_test.txt - 用户注册测试
测试用户注册功能，包括：
- 打开注册页面
- 填写注册信息
- 提交注册
- 验证注册成功

**涉及的关键字**: Open Registration Page, Input Registration Info, Click Register Button, Verify Registration Success

**涉及的API**: POST /api/users/register

### 04_api_user_query_test.txt - API用户查询测试
测试用户信息查询API，包括：
- 发送GET请求
- 验证响应状态码
- 验证响应数据

**涉及的关键字**: Send GET Request, Verify Response Status Code, Verify Response Contains Field

**涉及的API**: GET /api/users/{user_id}

### 05_api_product_create_test.txt - API商品创建测试
测试商品创建API，包括：
- 发送POST请求
- 验证响应状态码
- 验证商品创建成功

**涉及的关键字**: Send POST Request, Verify Response Status Code, Verify Response Field Value

**涉及的API**: POST /api/products

## API文档说明

### user_api.json
用户相关API文档（JSON格式），包含：
- POST /api/users/register - 用户注册
- POST /api/login - 用户登录
- GET /api/users/{user_id} - 获取用户信息
- PUT /api/users/{user_id} - 更新用户信息

### product_api.yaml
商品相关API文档（YAML格式），包含：
- GET /api/products/search - 搜索商品
- GET /api/products/{product_id} - 获取商品详情
- POST /api/products - 创建商品
- PUT /api/products/{product_id} - 更新商品

### order_api.md
订单相关API文档（Markdown格式），包含：
- POST /api/orders - 创建订单
- GET /api/orders/{order_id} - 获取订单详情
- PUT /api/orders/{order_id}/status - 更新订单状态

## 关键字库说明

### web_keywords.robot
Web自动化测试关键字库，提供：
- 页面导航关键字（Open Login Page, Open Home Page等）
- 输入操作关键字（Input Username, Input Password等）
- 点击操作关键字（Click Login Button, Click Search Button等）
- 验证关键字（Verify Welcome Message, Verify Search Results等）

### api_keywords.py
API测试关键字库（Python实现），提供：
- HTTP请求关键字（Send GET Request, Send POST Request等）
- 响应验证关键字（Verify Response Status Code, Verify Response Contains Field等）
- 数据处理关键字（Extract Response Field, Parse JSON Response等）

### common_keywords.robot
通用关键字库，提供：
- 等待关键字（Wait For Element, Wait For Response等）
- 日志关键字（Log Test Info, Log Error等）
- 数据生成关键字（Generate Random String, Generate Timestamp等）

## 预期输出

### 生成的Robot脚本
系统会根据手工测试案例自动生成Robot Framework脚本，保存在 `output/generated_tests/` 目录。

示例脚本见 `expected_outputs/example_generated_script.robot`

### 执行报告
系统会生成JSON和HTML两种格式的报告：
- JSON报告：包含完整的执行数据，适合程序处理
- HTML报告：可视化报告，适合人工查看

示例报告见 `expected_outputs/` 目录。

## 配置说明

`config.yaml` 文件包含项目特定的配置：

```yaml
system:
  project_path: "./project_autotest"  # 项目路径
  output_dir: "./project_autotest/output"  # 输出目录
  log_level: "INFO"
  max_retry_attempts: 3

ai_model:
  api_url: "https://ark.cn-beijing.volces.com/v1/chat/completions"
  api_key: "${AI_MODEL_API_KEY}"
  model: "default"
  timeout: 30

resource_manager:
  api_doc_patterns:
    - "api_docs/**/*.json"
    - "api_docs/**/*.yaml"
    - "api_docs/**/*.md"
  keyword_patterns:
    - "keywords/**/*.robot"
    - "keywords/**/*.py"
```

## 运行结果

运行示例后，你将看到：

1. **控制台输出**：显示执行进度和结果摘要
2. **生成的Robot脚本**：在 `autocases/` 目录
3. **执行报告**：在 `output/reports/` 目录
4. **日志文件**：在 `output/logs/` 目录

## 故障排除

### 问题1: AI API Key未配置
**错误信息**: `[!] 警告: AI模型API Key未配置`

**解决方法**: 设置环境变量 `AI_MODEL_API_KEY`

### 问题2: 资源未找到
**错误信息**: `[!] 资源扫描完成: 0 API文档, 0 关键字库`

**解决方法**: 检查 `config.yaml` 中的 `project_path` 配置是否正确

### 问题3: 测试执行失败
**说明**: 系统会自动重试最多3次，如果仍然失败，需要查看日志文件分析原因

## 扩展示例

你可以基于此示例项目：
1. 添加更多手工测试案例到 `testcases/` 目录
2. 添加更多API文档到 `api_docs/` 目录
3. 添加自定义关键字到 `keywords/` 目录
4. 修改 `config.yaml` 以适应你的项目需求

## 更多信息

- 主项目README: [../README.md](../README.md)
- CLI使用指南: [../docs/CLI_USAGE.md](../docs/CLI_USAGE.md)
- 设计文档: [../.kiro/specs/robot-test-automation-agent/design.md](../.kiro/specs/robot-test-automation-agent/design.md)
