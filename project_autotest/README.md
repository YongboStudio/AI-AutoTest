# Robot Framework 自动化测试项目

这是一个基于 Robot Framework 的自动化测试项目，集成了 Web UI 测试和 API 测试能力，支持通过 AI Agent 自动生成测试脚本。

## 目录

- [项目概述](#项目概述)
- [项目结构](#项目结构)
- [环境要求](#环境要求)
- [快速开始](#快速开始)
- [关键字库说明](#关键字库说明)
- [测试案例说明](#测试案例说明)
- [API文档说明](#api文档说明)
- [配置说明](#配置说明)
- [运行测试](#运行测试)
- [查看报告](#查看报告)
- [扩展开发](#扩展开发)
- [故障排除](#故障排除)

## 项目概述

本项目是一个完整的自动化测试解决方案，具有以下特点：

- **双模式测试**: 支持 Web UI 测试和 API 接口测试
- **关键字驱动**: 基于 Robot Framework 的关键字驱动测试框架
- **模块化设计**: 关键字库、测试数据、测试用例完全分离
- **AI 辅助**: 可通过 AI Agent 自动生成测试脚本
- **丰富的关键字库**: 提供 Web 操作、API 请求、数据验证等常用关键字
- **灵活配置**: 支持多环境配置和参数化测试

## 项目结构

```
project_autotest/
├── README.md                          # 项目说明文档
├── config.yaml                        # 项目配置文件
├── run_example.py                     # Python运行脚本
├── run_example.bat                    # Windows批处理运行脚本
├── run_example.sh                     # Linux/Mac Shell运行脚本
│
├── testcases/                         # 手工测试案例目录
│   ├── 01_user_login_test.txt        # 用户登录测试案例
│   ├── 02_product_search_test.txt    # 商品搜索测试案例
│   ├── 03_user_registration_test.txt # 用户注册测试案例
│   ├── 04_api_user_query_test.txt    # API用户查询测试案例
│   └── 05_api_product_create_test.txt # API商品创建测试案例
│
├── autocases/                         # AI生成的Robot脚本目录
│   └── .gitkeep
│
├── api_docs/                          # API接口文档目录
│   ├── user_api.json                 # 用户相关API文档（JSON格式）
│   ├── product_api.yaml              # 商品相关API文档（YAML格式）
│   └── order_api.md                  # 订单相关API文档（Markdown格式）
│
├── keywords/                          # 关键字库目录
│   ├── common.robot                  # 统一入口，导入所有关键字
│   ├── python/                       # Python实现的关键字库
│   │   └── api_keywords.py          # API测试关键字（HTTP请求、响应验证）
│   └── robot/                        # Robot Framework关键字库
│       ├── web_keywords.robot       # Web UI测试关键字（页面操作、元素交互）
│       └── toos.robot               # 通用工具关键字（数据生成、验证、等待）
│
├── resources/                         # 测试资源目录
│   └── variables.robot               # 全局变量定义（URL、超时、测试数据）
│
├── output/                            # 测试输出目录（运行时生成）
│   ├── robot_output/                 # Robot Framework原始输出
│   ├── reports/                      # 测试报告
│   └── logs/                         # 日志文件
│
└── expected/                          # 示例输出目录
    ├── README.md                     # 示例说明
    └── outputs/
        ├── example_generated_script.robot  # 示例生成的测试脚本
        ├── example_report.json            # 示例JSON格式报告
        └── example_report.html            # 示例HTML格式报告
```

## 环境要求

### 必需依赖

- Python 3.8+
- Robot Framework 6.0+
- SeleniumLibrary（用于Web测试）
- requests（用于API测试）

### 安装依赖

```bash
# 安装Robot Framework核心库
pip install robotframework

# 安装Web测试依赖
pip install robotframework-seleniumlibrary

# 安装API测试依赖
pip install requests

# 安装浏览器驱动（以Chrome为例）
# Windows: 下载chromedriver.exe并添加到PATH
# Linux/Mac: 
# brew install chromedriver  # Mac
# apt-get install chromium-chromedriver  # Ubuntu
```

### 可选依赖

```bash
# 如果需要使用AI Agent自动生成测试脚本
pip install openai  # 或其他AI模型SDK
```

## 快速开始

### 1. 克隆或下载项目

```bash
git clone <repository-url>
cd project_autotest
```

### 2. 安装依赖

```bash
pip install -r requirements.txt
```

### 3. 配置环境变量（可选，用于AI Agent）

```bash
# Linux/Mac
export AI_MODEL_API_KEY=your_api_key_here

# Windows CMD
set AI_MODEL_API_KEY=your_api_key_here

# Windows PowerShell
$env:AI_MODEL_API_KEY="your_api_key_here"
```

### 4. 运行测试

#### 方式1: 直接运行Robot脚本

```bash
# 运行示例生成的脚本
robot expected/outputs/example_generated_script.robot

# 运行指定目录下的所有测试
robot autocases/
```

#### 方式2: 使用项目提供的运行脚本

```bash
# Python脚本（跨平台）
python run_example.py

# Linux/Mac Shell脚本
chmod +x run_example.sh
./run_example.sh

# Windows批处理脚本
run_example.bat
```

#### 方式3: 通过AI Agent生成并运行（需要配置AI API）

```bash
# 从项目根目录运行
python main.py --config project_autotest/config.yaml --test-case project_autotest/testcases/01_user_login_test.txt
```

## 关键字库说明

### common.robot - 统一入口

这是所有关键字的统一入口文件，导入了 `python/` 和 `robot/` 目录下的所有关键字库。在测试脚本中只需引用这一个文件即可使用所有关键字。

```robot
*** Settings ***
Resource    keywords/common.robot
```

### Web UI 测试关键字 (web_keywords.robot)

提供Web自动化测试相关的关键字，基于 SeleniumLibrary 实现。

**页面导航类**
- `Open Login Page` - 打开登录页面
- `Open Home Page` - 打开首页
- `Open Registration Page` - 打开注册页面

**输入操作类**
- `Input Username` - 输入用户名
- `Input Password` - 输入密码
- `Input Search Keyword` - 输入搜索关键词
- `Input Registration Info` - 填写注册信息

**点击操作类**
- `Click Login Button` - 点击登录按钮
- `Click Search Button` - 点击搜索按钮
- `Click Register Button` - 点击注册按钮

**验证类**
- `Verify Welcome Message` - 验证欢迎消息
- `Verify Search Results` - 验证搜索结果
- `Verify Registration Success` - 验证注册成功

**等待类**
- `Wait For Element` - 等待元素出现
- `Wait For Page Load` - 等待页面加载完成

**其他**
- `Close All Browsers` - 关闭所有浏览器
- `Take Screenshot On Failure` - 失败时截图

### API 测试关键字 (api_keywords.py)

提供API接口测试相关的关键字，基于 requests 库实现。

**配置类**
- `Set Base URL` - 设置API基础URL
- `Set Request Timeout` - 设置请求超时时间

**HTTP请求类**
- `Send GET Request` - 发送GET请求
- `Send POST Request` - 发送POST请求
- `Send PUT Request` - 发送PUT请求

**响应验证类**
- `Verify Response Status Code` - 验证响应状态码
- `Verify Response Contains Field` - 验证响应包含指定字段
- `Verify Response Field Value` - 验证响应字段的值

**数据提取类**
- `Extract Response Field` - 提取响应中的字段值
- `Get Response JSON` - 获取响应的JSON数据

**调试类**
- `Log Response` - 记录响应信息到日志

### 通用工具关键字 (toos.robot)

提供通用的工具类关键字。

**等待类**
- `Wait For Response` - 等待响应（模拟延迟）
- `Sleep Seconds` - 休眠指定秒数

**日志类**
- `Log Test Info` - 记录测试信息
- `Log Error` - 记录错误信息

**数据生成类**
- `Generate Random String` - 生成随机字符串
- `Generate Timestamp` - 生成时间戳
- `Generate Random Email` - 生成随机邮箱地址
- `Generate Random Username` - 生成随机用户名

**数据验证类**
- `Verify String Contains` - 验证字符串包含指定内容
- `Verify String Equals` - 验证字符串相等
- `Verify Number Equals` - 验证数字相等
- `Verify Number Greater Than` - 验证数字大于指定值
- `Verify List Contains` - 验证列表包含指定元素
- `Verify List Length` - 验证列表长度

**数据转换类**
- `Convert String To Integer` - 将字符串转换为整数
- `Convert String To Number` - 将字符串转换为数字
- `Format Date` - 格式化日期
- `Get Current Timestamp` - 获取当前时间戳

**其他**
- `Create Test Data Dictionary` - 创建测试数据字典
- `Repeat Keyword Until Success` - 重复执行关键字直到成功

## 测试案例说明

### 01_user_login_test.txt - 用户登录测试

**测试目标**: 验证用户能够使用正确的用户名和密码成功登录系统

**测试步骤**:
1. 打开登录页面 http://example.com/login
2. 输入用户名 "test_user"
3. 输入密码 "test_password123"
4. 点击登录按钮
5. 等待页面跳转

**预期结果**:
- 用户成功登录
- 页面跳转到首页
- 显示欢迎消息
- 登录按钮变为退出按钮

**涉及的关键字**: `Open Login Page`, `Input Username`, `Input Password`, `Click Login Button`, `Verify Welcome Message`

### 02_product_search_test.txt - 商品搜索测试

**测试目标**: 验证商品搜索功能正常工作

**测试步骤**:
1. 打开首页
2. 输入搜索关键词
3. 点击搜索按钮
4. 验证搜索结果

**涉及的关键字**: `Open Home Page`, `Input Search Keyword`, `Click Search Button`, `Verify Search Results`

**涉及的API**: GET /api/products/search

### 03_user_registration_test.txt - 用户注册测试

**测试目标**: 验证新用户注册流程

**测试步骤**:
1. 打开注册页面
2. 填写注册信息（用户名、邮箱、密码）
3. 提交注册
4. 验证注册成功

**涉及的关键字**: `Open Registration Page`, `Input Registration Info`, `Click Register Button`, `Verify Registration Success`

**涉及的API**: POST /api/users/register

### 04_api_user_query_test.txt - API用户查询测试

**测试目标**: 验证通过API能够正确查询用户信息

**测试步骤**:
1. 设置API基础URL
2. 发送GET请求到 /api/users/12345
3. 验证响应状态码为 200
4. 验证响应包含必需字段
5. 验证字段值正确

**预期结果**:
- API返回正确的用户信息
- 响应格式为JSON
- 所有必需字段都存在
- 字段值与预期一致

**涉及的关键字**: `Set Base URL`, `Send GET Request`, `Verify Response Status Code`, `Verify Response Contains Field`, `Verify Response Field Value`

**涉及的API**: GET /api/users/{user_id}

### 05_api_product_create_test.txt - API商品创建测试

**测试目标**: 验证商品创建API功能

**测试步骤**:
1. 设置API基础URL
2. 准备商品数据
3. 发送POST请求
4. 验证响应状态码
5. 验证商品创建成功

**涉及的关键字**: `Send POST Request`, `Verify Response Status Code`, `Verify Response Field Value`

**涉及的API**: POST /api/products

## API文档说明

项目中的API文档支持多种格式，用于描述接口规范和测试参考。

### user_api.json

用户相关API文档（JSON格式），包含以下接口：

- `POST /api/users/register` - 用户注册
- `POST /api/login` - 用户登录
- `GET /api/users/{user_id}` - 获取用户信息
- `PUT /api/users/{user_id}` - 更新用户信息

### product_api.yaml

商品相关API文档（YAML格式），包含以下接口：

- `GET /api/products/search` - 搜索商品
- `GET /api/products/{product_id}` - 获取商品详情
- `POST /api/products` - 创建商品
- `PUT /api/products/{product_id}` - 更新商品

### order_api.md

订单相关API文档（Markdown格式），包含以下接口：

- `POST /api/orders` - 创建订单
- `GET /api/orders/{order_id}` - 获取订单详情
- `PUT /api/orders/{order_id}/status` - 更新订单状态

这些API文档可以被AI Agent读取，用于自动生成API测试脚本。

## 配置说明

### config.yaml - 项目配置文件

项目的核心配置文件，包含以下配置项：

#### 系统配置 (system)

```yaml
system:
  project_path: "./project_autotest"    # 项目根路径
  output_dir: "./project_autotest/output"  # 测试输出目录
  log_level: "INFO"                     # 日志级别: DEBUG, INFO, WARNING, ERROR
  max_retry_attempts: 3                 # 测试失败时的最大重试次数
```

#### AI模型配置 (ai_model)

用于AI Agent自动生成测试脚本的配置：

```yaml
ai_model:
  api_url: "https://ark.cn-beijing.volces.com/v1/chat/completions"
  api_key: "${AI_MODEL_API_KEY}"        # 从环境变量读取API Key
  model: "default"                      # 使用的模型名称
  timeout: 30                           # 请求超时时间（秒）
  max_retries: 3                        # API请求失败时的最大重试次数
```

#### 资源管理配置 (resource_manager)

定义如何扫描和管理项目资源：

```yaml
resource_manager:
  api_doc_patterns:                     # API文档扫描规则
    - "api_docs/**/*.json"
    - "api_docs/**/*.yaml"
    - "api_docs/**/*.yml"
    - "api_docs/**/*.md"
  
  keyword_patterns:                     # 关键字库扫描规则
    - "keywords/**/*.robot"
    - "keywords/**/*.py"
  
  cache_enabled: true                   # 启用资源缓存
  cache_ttl: 3600                       # 缓存过期时间（秒）
```

#### Robot Framework执行配置 (execution)

```yaml
execution:
  robot_options:                        # Robot Framework命令行选项
    - "--outputdir"
    - "./project_autotest/output/robot_output"
    - "--loglevel"
    - "DEBUG"
    - "--report"
    - "report.html"
    - "--log"
    - "log.html"
```

#### 日志配置 (logging)

```yaml
logging:
  main_agent_log: "./project_autotest/output/logs/main_agent.log"
  execution_agent_log: "./project_autotest/output/logs/execution_agent.log"
  analysis_agent_log: "./project_autotest/output/logs/analysis_agent.log"
  repair_agent_log: "./project_autotest/output/logs/repair_agent.log"
  rotation: "daily"                     # 日志轮转: daily, weekly, size
  retention_days: 30                    # 日志保留天数
```

### variables.robot - 全局变量定义

定义测试中使用的全局变量：

```robot
*** Variables ***
# 基础配置
${BASE_URL}              http://example.com
${API_BASE_URL}          http://api.example.com

# 浏览器配置
${BROWSER}               Chrome
${BROWSER_WIDTH}         1920
${BROWSER_HEIGHT}        1080

# 超时配置
${DEFAULT_TIMEOUT}       10s
${LONG_TIMEOUT}          30s
${SHORT_TIMEOUT}         5s

# 测试用户
${TEST_USERNAME}         test_user
${TEST_PASSWORD}         test_password123
${TEST_EMAIL}            test@example.com

# 测试数据
${SEARCH_KEYWORD}        手机
${PRODUCT_NAME}          iPhone 15
${PRODUCT_PRICE}         5999
```

可以根据不同环境修改这些变量值，实现环境切换。

## 运行测试

### 直接运行Robot脚本

```bash
# 运行单个测试文件
robot expected/outputs/example_generated_script.robot

# 运行整个目录的测试
robot autocases/

# 指定输出目录
robot --outputdir output/robot_output autocases/

# 指定标签运行
robot --include smoke autocases/

# 并行运行测试（需要安装pabot）
pabot --processes 4 autocases/
```

### 使用自定义选项运行

```bash
# 设置日志级别
robot --loglevel DEBUG autocases/

# 生成自定义报告名称
robot --report custom_report.html --log custom_log.html autocases/

# 设置变量
robot --variable BROWSER:Firefox --variable BASE_URL:http://test.example.com autocases/

# 失败时重试
robot --rerunfailed output/output.xml --output rerun.xml autocases/
```

### 查看测试结果

运行完成后，在输出目录中可以找到：

1. **控制台输出**: 实时显示测试执行进度和结果摘要
2. **report.html**: 可视化测试报告，包含测试统计和详细结果
3. **log.html**: 详细的执行日志，包含每个关键字的执行情况
4. **output.xml**: 机器可读的XML格式结果文件
5. **截图**: 测试失败时自动截取的页面截图

## 查看报告

### HTML报告

在浏览器中打开 `output/robot_output/report.html`：

- 测试统计信息（通过/失败数量、执行时间）
- 测试用例列表及状态
- 失败用例的详细信息
- 标签统计
- 测试套件层级结构

### HTML日志

在浏览器中打开 `output/robot_output/log.html`：

- 每个测试用例的详细执行步骤
- 每个关键字的参数和返回值
- 失败时的错误信息和堆栈跟踪
- 截图和其他附件
- 时间线视图

### 示例报告

项目提供了示例报告供参考：

- `expected/outputs/example_report.html` - HTML格式示例报告
- `expected/outputs/example_report.json` - JSON格式示例报告
- `expected/outputs/example_generated_script.robot` - 示例生成的测试脚本

## 扩展开发

### 添加自定义Web关键字

在 `keywords/robot/web_keywords.robot` 中添加新的关键字：

```robot
*** Keywords ***
My Custom Keyword
    [Documentation]    自定义关键字说明
    [Arguments]    ${arg1}    ${arg2}
    # 实现逻辑
    Log    执行自定义操作
    Click Element    ${arg1}
    Input Text    ${arg2}    测试数据
```

### 添加自定义API关键字

在 `keywords/python/api_keywords.py` 中添加新的方法：

```python
@keyword("My Custom API Keyword")
def my_custom_api_keyword(self, param1, param2):
    """
    自定义API关键字
    
    参数:
        param1: 参数1说明
        param2: 参数2说明
    """
    # 实现逻辑
    response = self.session.get(f"{self.base_url}/custom/{param1}")
    return response
```

### 添加新的测试案例

1. 在 `testcases/` 目录创建新的文本文件
2. 按照以下格式编写测试案例：

```
测试场景：[测试场景名称]

描述：[测试描述]

步骤1：[操作步骤]
步骤2：[操作步骤]
...

预期结果：
- [预期结果1]
- [预期结果2]
...
```

3. 使用AI Agent生成Robot脚本或手动编写

### 添加新的API文档

在 `api_docs/` 目录添加API文档文件，支持以下格式：

- JSON格式（OpenAPI/Swagger）
- YAML格式（OpenAPI/Swagger）
- Markdown格式（自定义格式）

### 环境配置

创建不同环境的变量文件：

```robot
# resources/variables_dev.robot
*** Variables ***
${BASE_URL}    http://dev.example.com
${API_BASE_URL}    http://api-dev.example.com

# resources/variables_prod.robot
*** Variables ***
${BASE_URL}    http://example.com
${API_BASE_URL}    http://api.example.com
```

运行时指定环境：

```bash
robot --variablefile resources/variables_dev.robot autocases/
```

## 故障排除

### 问题1: 浏览器驱动未找到

**错误信息**: `WebDriverException: Message: 'chromedriver' executable needs to be in PATH`

**解决方法**:
- 下载对应浏览器版本的驱动程序
- 将驱动程序添加到系统PATH环境变量
- 或使用 webdriver-manager 自动管理驱动

```bash
pip install webdriver-manager
```

### 问题2: 元素定位失败

**错误信息**: `Element with locator 'id:xxx' not found`

**解决方法**:
- 检查元素定位器是否正确
- 增加等待时间，确保页面加载完成
- 使用 `Wait Until Element Is Visible` 关键字
- 检查页面是否有iframe，需要先切换到iframe

### 问题3: API请求超时

**错误信息**: `requests.exceptions.Timeout`

**解决方法**:
- 增加请求超时时间：`Set Request Timeout    60`
- 检查网络连接
- 检查API服务是否正常运行
- 检查防火墙设置

### 问题4: 导入关键字失败

**错误信息**: `Importing library 'xxx' failed`

**解决方法**:
- 检查依赖是否已安装：`pip list`
- 检查Python路径是否正确
- 检查关键字文件路径是否正确
- 重新安装依赖：`pip install --upgrade robotframework`

### 问题5: AI API Key未配置

**错误信息**: `[!] 警告: AI模型API Key未配置`

**解决方法**:
```bash
# Linux/Mac
export AI_MODEL_API_KEY=your_api_key_here

# Windows
set AI_MODEL_API_KEY=your_api_key_here
```

### 问题6: 中文乱码

**解决方法**:
- 确保文件编码为UTF-8
- 在Robot文件开头添加：`# -*- coding: utf-8 -*-`
- 设置控制台编码：`chcp 65001`（Windows）

### 问题7: 测试执行失败

**解决方法**:
- 查看 `output/robot_output/log.html` 详细日志
- 检查失败截图（如果有）
- 启用DEBUG日志级别：`robot --loglevel DEBUG`
- 使用 `--rerunfailed` 选项重新运行失败的测试

## 最佳实践

### 1. 关键字命名规范

- 使用描述性的名称，清楚表达关键字的功能
- 使用动词开头，如 `Open`, `Click`, `Verify`, `Get`
- 保持一致的命名风格

### 2. 测试数据管理

- 将测试数据集中在 `variables.robot` 中
- 敏感数据使用环境变量
- 使用数据驱动测试处理多组测试数据

### 3. 错误处理

- 在关键字中添加适当的错误处理
- 使用 `Run Keyword And Return Status` 处理可能失败的操作
- 在 `[Teardown]` 中清理资源

### 4. 日志和报告

- 使用 `Log` 关键字记录关键信息
- 失败时自动截图
- 定期清理旧的日志和报告文件

### 5. 代码复用

- 将通用操作封装为关键字
- 使用 `common.robot` 统一管理关键字导入
- 避免在测试用例中直接使用底层库关键字

## 相关资源

- [Robot Framework 官方文档](https://robotframework.org/)
- [SeleniumLibrary 文档](https://robotframework.org/SeleniumLibrary/)
- [Robot Framework 用户指南](https://robotframework.org/robotframework/latest/RobotFrameworkUserGuide.html)
- [Robot Framework 最佳实践](https://github.com/robotframework/HowToWriteGoodTestCases)

## 许可证

本项目仅供学习和参考使用。

## 联系方式

如有问题或建议，请通过以下方式联系：

- 提交 Issue
- 发送邮件
- 项目讨论区

---

**最后更新**: 2024年11月
