# Implementation Plan

- [x] 1. 项目初始化和基础设施搭建

  - 创建项目目录结构（src/agents, src/core, src/utils, tests 等）
  - 更新 pyproject.toml 添加所有必需依赖（robotframework, pyyaml, jinja2 等）
  - 实现配置管理模块（src/core/config.py），支持从 YAML 文件和环境变量读取配置
  - 实现结构化日志系统（src/core/logger.py），支持多个日志文件和日志级别配置
  - 创建示例配置文件（config.yaml）
  - _Requirements: 9.1, 9.2, 9.5_

- [ ] 2. 实现核心数据模型

  - 创建 src/core/models.py 文件
  - 定义 TestScenario 和 TestStep 数据类
  - 定义 RobotScript、RobotTestCase 和 RobotStep 数据类
  - 定义 TestLog 和 ExecutionResult 数据类
  - 定义 APIDocument、APISpec、KeywordLibrary 和 KeywordSpec 数据类
  - 定义 Message、Task 和 TaskResult 数据类
  - 定义 FailureReport 和 ScriptPatch 数据类
  - 为所有数据类实现 to_dict()和 from_dict()方法用于序列化
  - _Requirements: 1.1, 2.1, 3.2, 4.2_

- [ ] 3. 实现消息总线（Message Bus）

  - [ ] 3.1 实现基础消息总线接口和内存实现

    - 创建 src/core/message_bus.py 文件
    - 定义 BaseMessageBus 抽象基类，包含 publish、subscribe、send_task、get_result 等抽象方法
    - 实现 InMemoryMessageBus 类，使用 Queue 实现任务队列
    - 实现消息发布订阅机制，使用字典存储 topic 到 handler 的映射

    - 实现任务结果存储，使用字典存储 task_id 到 result 的映射
    - 实现 get_result 方法支持超时等待
    - _Requirements: 10.1, 10.2, 10.3_

  - [ ] 3.2 实现 Agent 注册和消息路由

    - 在 InMemoryMessageBus 中实现 register_agent 方法
    - 实现消息路由逻辑，根据 agent_id 从注册表中查找 Agent 并分发任务

    - 实现 UUID 生成器用于 task_id 和 message_id
    - 实现后台线程处理任务队列，调用对应 Agent 的 execute_task 方法
    - _Requirements: 10.4, 10.5_

- [ ] 4. 实现 Resource Manager（资源管理器）

  - [x] 4.1 实现文件扫描和索引功能

    - 创建 src/core/resource_manager.py 文件
    - 实现 ResourceManager 类的**init**和 initialize 方法
    - 实现 scan_api_documents 方法，使用 glob 模式匹配扫描 JSON/YAML/Markdown 文件
    - 实现 scan_keyword_libraries 方法，扫描.robot 和.py 文件
    - 实现文件路径验证，确保路径在项目目录内
    - _Requirements: 7.1, 7.3, 9.3_

  - [ ] 4.2 实现 API 文档解析器

    - 创建 src/utils/parsers.py 文件
    - 实现 parse_json_api 方法，解析 JSON 格式 API 文档
    - 实现 parse_yaml_api 方法，使用 PyYAML 解析 YAML 格式
    - 实现 parse_markdown_api 方法，使用正则表达式提取 API 规格
    - 在 ResourceManager 中构建 API 端点索引（字典：endpoint -> APISpec）

    - _Requirements: 7.2_

  - [ ] 4.3 实现关键字库解析器

    - 在 src/utils/parsers.py 中实现 parse_robot_keywords 方法
    - 使用 robot.parsing 模块解析.robot 文件，提取关键字定义
    - 实现 parse_python_keywords 方法，使用 ast 模块解析 Python 文件
    - 提取关键字名称、参数列表和文档字符串
    - 在 ResourceManager 中构建关键字索引（字典：keyword_name -> KeywordSpec）

    - _Requirements: 7.4_

  - [ ] 4.4 实现资源缓存机制

    - 在 ResourceManager 中实现 functools.lru_cache 装饰器缓存资源查询
    - 实现 get_api_by_endpoint 方法，从索引中查询 API 规格
    - 实现 get_keyword_by_name 方法，从索引中查询关键字规格

    - 实现 get_all_keywords 方法，返回所有可用关键字列表
    - 实现 refresh 方法，清除缓存并重新扫描资源
    - _Requirements: 7.5_

- [ ] 5. 实现 AI Model Client（AI 模型客户端）

  - [ ] 5.1 实现基础 HTTP 客户端

    - 创建 src/core/ai_client.py 文件

    - 实现 AIModelClient 类，使用 requests.Session 创建 HTTP 连接池
    - 在**init**方法中配置 API URL、API Key 和超时时间
    - 实现\_make_request 私有方法，封装 HTTP POST 请求
    - 在请求头中添加 Authorization: Bearer {api_key}
    - _Requirements: 6.2, 6.3_

  - [x] 5.2 实现重试和错误处理

    - 在\_make_request 方法中实现重试循环（最多 3 次）
    - 实现指数退避延迟计算（1s, 2s, 4s）
    - 捕获 requests.exceptions（ConnectionError, Timeout, HTTPError）
    - 记录每次重试的错误日志
    - 达到最大重试次数后抛出 AIModelException
    - _Requirements: 6.5, 9.1_

  - [ ] 5.3 实现 chat completion 接口

    - 实现 chat_completion 方法，接收 messages、temperature、max_tokens 参数
    - 构建请求 payload，格式为{"model": model, "messages": messages, ...}
    - 调用\_make_request 发送 POST 请求到/v1/chat/completions
    - 解析响应 JSON，提取 choices[0].message.content
    - 处理 API 错误响应（如 rate limit、invalid request）
    - _Requirements: 6.4_

  - [ ] 5.4 实现高级 AI 功能接口
    - 创建 src/utils/prompts.py 文件，定义 prompt 模板
    - 实现 generate_robot_script 方法，构建包含场景和资源的 prompt
    - 实现 analyze_failure 方法，构建包含日志和脚本的分析 prompt
    - 实现 suggest_fix 方法，构建包含失败报告的修复 prompt
    - 在 AIModelClient 中调用 chat_completion 并解析结果
    - _Requirements: 1.3, 3.5, 4.3_

- [ ] 6. 实现 Base Agent 抽象类

  - 创建 src/agents/base_agent.py 文件
  - 定义 BaseAgent 抽象基类，继承自 abc.ABC
  - 定义 execute_task 抽象方法，接收 Task 参数返回 TaskResult
  - 在**init**方法中初始化 logger，使用 agent_id 作为日志文件名
  - 实现\_log_error 方法，统一处理异常日志记录
  - 在 execute_task 中添加 try-except 包装，捕获所有异常并返回错误 TaskResult
  - _Requirements: 9.1, 9.2, 10.2_

- [x] 7. 实现 Execution Agent（执行 Agent）

  - [x] 7.1 实现 Robot 脚本加载和验证

    - 创建 src/agents/execution_agent.py 文件
    - 实现 ExecutionAgent 类，继承自 BaseAgent
    - 实现 load_robot_script 方法，使用 open()读取.robot 文件内容
    - 实现 validate_syntax 方法，使用 robot.parsing.TestData 解析脚本
    - 捕获解析异常，返回 ValidationResult 对象

    - _Requirements: 2.1, 2.2_

  - [x] 7.2 实现 Robot 测试执行

    - 实现 run_robot_test 方法，调用 robot.run()执行测试
    - 配置 outputdir 参数指向临时输出目录
    - 配置 loglevel 为 DEBUG 以获取详细日志

    - 捕获 robot.run()的返回码（0=成功，非 0=失败）
    - 使用 subprocess 或直接调用 robot.run_cli
    - _Requirements: 2.3_

  - [x] 7.3 实现日志捕获

    - 实现 capture_logs 方法，读取输出目录中的文件

    - 读取 output.xml 文件内容
    - 读取 log.html 和 report.html 文件内容
    - 捕获执行过程中的 stdout 和 stderr（使用 io.StringIO 或 subprocess.PIPE）
    - 构建 TestLog 数据对象，包含所有日志内容
    - _Requirements: 2.4_

  - [x] 7.4 实现任务执行流程

    - 实现 execute_task 方法，接收包含 script_path 的 Task
    - 调用 load_robot_script 加载脚本
    - 调用 validate_syntax 验证语法
    - 如果验证通过，调用 run_robot_test 执行
    - 调用 capture_logs 获取日志
    - 构建 ExecutionResult 对象，包含状态、时间戳、日志等
    - 返回 TaskResult，payload 包含 ExecutionResult
    - _Requirements: 2.5_

- [x] 8. 实现 Log Analysis Agent（日志分析 Agent）

  - [x] 8.1 实现 Robot 日志解析

    - 创建 src/agents/log_analysis_agent.py 文件
    - 实现 LogAnalysisAgent 类，继承自 BaseAgent
    - 实现 parse_robot_log 方法，使用 xml.etree.ElementTree.parse 解析 output.xml
    - 遍历 XML 树，提取<test>、<kw>、<status>元素
    - 构建 ParsedLog 对象，包含测试用例列表和关键字执行记录
    - _Requirements: 3.2_

  - [x] 8.2 实现错误信息提取

    - 实现 extract_error_info 方法，接收 ParsedLog 参数
    - 查找 status="FAIL"的测试用例和关键字
    - 提取<msg>元素中的错误消息
    - 提取堆栈跟踪信息（如果存在）
    - 构建 ErrorInfo 对象，包含 error_message、stack_trace、failed_test、failed_keyword
    - _Requirements: 3.2_

  - [x] 8.3 实现错误分类

    - 实现 classify_error_type 方法，接收 ErrorInfo 参数
    - 定义错误模式字典（如"No keyword with name"->KEYWORD_ERROR）
    - 使用正则表达式匹配错误消息
    - 返回 ErrorType 枚举值（SYNTAX_ERROR, KEYWORD_ERROR, ASSERTION_ERROR 等）
    - 如果无法匹配，返回 UNKNOWN_ERROR
    - _Requirements: 3.3_

  - [x] 8.4 实现失败定位

    - 实现 locate_failure_point 方法，接收 ErrorInfo 和 RobotScript 参数
    - 从 XML 中提取失败关键字的行号（lineno 属性）
    - 如果 XML 中没有行号，通过关键字名称在脚本中搜索
    - 构建 FailureLocation 对象，包含 line_number、keyword_name、test_case_name
    - _Requirements: 3.4_

  - [x] 8.5 实现失败报告生成

    - 实现 generate_failure_report 方法，整合所有分析结果
    - 调用 AIModelClient.analyze_failure 方法，传入日志和脚本
    - 解析 AI 返回的根因分析和修复建议
    - 构建 FailureReport 对象，包含 error_type、root_cause、recommended_actions
    - 实现 execute_task 方法，协调上述所有步骤并返回 FailureReport
    - _Requirements: 3.5_

- [x] 9. 实现 Repair Agent（修复 Agent）

  - [x] 9.1 实现失败分析

    - 创建 src/agents/repair_agent.py 文件
    - 实现 RepairAgent 类，继承自 BaseAgent
    - 实现 analyze_failure 方法，接收 FailureReport 和 script_path 参数
    - 读取当前 Robot 脚本内容
    - 根据 error_type 确定 RepairStrategy（使用字典映射）
    - 返回 RepairStrategy 枚举值
    - _Requirements: 4.2_

  - [x] 9.2 实现修复方案生成

    - 实现 generate_fix 方法，接收 FailureReport、RobotScript 和 RepairStrategy 参数
    - 调用 AIModelClient.suggest_fix 方法，传入失败报告和脚本
    - 解析 AI 返回的修复建议（包含行号、旧内容、新内容）
    - 构建 ScriptPatch 对象，包含 strategy、line_number、old_content、new_content
    - 支持多种修复策略的 prompt 模板
    - _Requirements: 4.3_

  - [x] 9.3 实现脚本补丁应用

    - 实现 apply_patch 方法，接收 script_path 和 ScriptPatch 参数
    - 创建备份文件（script_path + ".backup"）
    - 读取原始脚本，按行分割
    - 根据 line_number 替换指定行的内容
    - 写回修改后的脚本到原文件
    - _Requirements: 4.5_

  - [x] 9.4 实现修复验证

    - 实现 validate_fix 方法，接收 fixed_script_path 和 ResourceManager 参数
    - 使用 robot.parsing 验证脚本语法
    - 提取脚本中使用的所有关键字
    - 调用 ResourceManager.get_keyword_by_name 验证关键字存在
    - 提取脚本中的 API 端点（通过正则或解析）
    - 调用 ResourceManager.get_api_by_endpoint 验证 API 存在
    - 返回 ValidationResult 对象
    - 实现 execute_task 方法，协调分析、生成、应用、验证流程
    - _Requirements: 4.4_

- [x] 10. 实现 Main Agent（主控 Agent）

  - [x] 10.1 实现测试案例解析

    - 创建 src/agents/main_agent.py 文件
    - 实现 MainAgent 类，继承自 BaseAgent
    - 实现 parse_test_scenario 方法，接收 test_case 字符串
    - 使用正则表达式提取"步骤 X"和"预期结果"
    - 调用 AIModelClient 辅助解析复杂场景
    - 构建 TestScenario 对象，包含 title、description、test_steps
    - _Requirements: 1.1_

  - [x] 10.2 实现 Robot 脚本生成

    - 实现 generate_robot_script 方法，接收 TestScenario 参数
    - 调用 ResourceManager.get_all_keywords 获取可用关键字
    - 调用 ResourceManager 获取 API 文档
    - 构建 ProjectResources 对象
    - 调用 AIModelClient.generate_robot_script 生成脚本内容
    - 使用 robot.parsing 验证生成的脚本语法
    - 保存脚本到指定目录（如 output/generated_tests/）
    - 返回 RobotScript 对象
    - _Requirements: 1.2, 1.3, 1.4, 1.5_

  - [x] 10.3 实现任务分发

    - 实现 dispatch_task 方法，接收 agent_type 和 task_payload 参数
    - 构建 Task 对象，生成唯一 task_id
    - 调用 MessageBus.send_task 发送任务
    - 调用 MessageBus.get_result 等待结果（设置超时 30 秒）
    - 处理超时异常，记录错误日志
    - 返回 TaskResult 对象
    - _Requirements: 2.1, 3.1, 4.1_

  - [x] 10.4 实现重试逻辑管理

    - 实现 manage_retry_logic 方法，接收 ExecutionResult 参数
    - 维护 retry_count 实例变量，初始化为 0
    - 每次失败时递增 retry_count
    - 如果 retry_count < 3，返回 True（继续重试）
    - 如果 retry_count >= 3，记录人工介入日志，返回 False
    - _Requirements: 5.3, 5.5_

  - [x] 10.5 实现主流程编排

    - 实现 process_manual_test_case 方法，接收 test_case 字符串
    - 步骤 1：调用 parse_test_scenario 解析场景
    - 步骤 2：调用 generate_robot_script 生成脚本
    - 步骤 3：调用 dispatch_task 发送执行任务到 ExecutionAgent
    - 步骤 4：如果执行失败，调用 dispatch_task 发送分析任务到 LogAnalysisAgent
    - 步骤 5：调用 dispatch_task 发送修复任务到 RepairAgent
    - 步骤 6：调用 manage_retry_logic 判断是否重试
    - 步骤 7：如果需要重试，回到步骤 3 重新执行
    - 步骤 8：生成最终 ExecutionResult
    - 使用状态变量跟踪当前阶段（PARSING, GENERATING, EXECUTING 等）
    - _Requirements: 5.1, 5.2, 5.4_

- [x] 11. 实现 Report Generator（报告生成器）

  - [x] 11.1 实现 JSON 格式报告

    - 创建 src/core/report_generator.py 文件
    - 实现 ReportGenerator 类
    - 实现 generate_json_report 方法，接收 ExecutionResult 和其他上下文数据
    - 构建报告字典，包含 test_case、generated_script、execution_results、repair_actions
    - 添加时间戳（start_time, end_time）和统计信息（success_rate, retry_count）
    - 使用 json.dump 保存到文件
    - _Requirements: 8.1, 8.2, 8.3_

  - [x] 11.2 实现 HTML 格式报告

    - 创建 templates/report_template.html 文件
    - 实现 generate_html_report 方法，接收与 JSON 相同的参数
    - 使用 jinja2.Environment 加载模板
    - 在模板中渲染测试案例、脚本、执行结果、失败分析
    - 添加 CSS 样式美化报告
    - 添加成功率饼图（可使用 Chart.js 或纯 CSS）
    - 保存 HTML 到文件
    - _Requirements: 8.4, 8.5_

- [x] 12. 实现 CLI 接口

  - 更新 main.py 作为命令行入口
  - 使用 argparse 实现命令行参数解析
  - 添加--config 参数指定配置文件路径（默认 config.yaml）
  - 添加--test-case 参数指定测试案例文件路径
  - 添加--test-text 参数直接输入测试案例文本
  - 实现 main 函数：加载配置、初始化组件、调用 MainAgent.process_manual_test_case
  - 显示执行进度（使用 tqdm 或简单的 print）
  - 显示结果摘要（成功/失败、重试次数、报告路径）
  - _Requirements: 1.1, 8.1_

- [x] 13. 集成测试和端到端验证

  - [x] 13.1 准备测试数据

    - 创建示例手工测试案例
    - 创建示例 API 文档（JSON/YAML 格式）
    - 创建示例关键字库（.robot 和.py 文件）
    - _Requirements: 7.1, 7.2, 7.3_

  - [x] 13.2 实现端到端测试

    - 编写端到端测试脚本
    - 测试完整流程：从手工案例到自动执行
    - 验证生成的 Robot 脚本可执行
    - 验证失败案例能够自动修复
    - _Requirements: 1.1, 2.3, 3.5, 4.5, 5.4_

  - [x] 13.3 测试错误处理和重试

    - 测试 AI 模型 API 调用失败的重试逻辑
    - 测试达到最大重试次数的场景
    - 测试文件操作失败的错误处理
    - _Requirements: 5.3, 5.5, 6.5, 9.4_

- [ ]\* 14. 文档和示例

  - [ ]\* 14.1 编写用户文档


    - 编写 README.md，包含项目介绍和快速开始
    - 编写配置文档，说明所有配置项
    - 编写 API 文档，说明如何集成自定义模型

  - [x] 14.2 创建示例项目






    - 创建完整的示例项目结构
    - 包含示例 API 文档和关键字库
    - 包含多个示例手工测试案例
    - 提供运行脚本和预期输出

- [x] 15. 性能优化和扩展功能






  - [x] 15.1 实现性能优化



    - 优化资源索引缓存策略
    - 实现并行测试执行（支持多个案例同时处理）
    - 优化 AI 模型 API 调用（批量请求、缓存结果）

  - [x] 15.2 实现插件化扩展



    - 实现 Agent 插件注册机制
    - 实现自定义资源解析器注册
    - 实现自定义修复策略注册
    - 编写插件开发文档
    - _Requirements: 10.5_
