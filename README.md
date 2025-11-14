# Robot Test Automation Agent - CLI使用指南

## 概述

Robot Test Automation Agent 是一个AI驱动的自动化测试系统，能够将手工测试案例自动转换为RobotFramework自动化脚本，并自动执行、分析和修复测试。

## 安装

```bash
# 安装依赖
pip install -r requirements.txt

# 或使用uv
uv sync
```

## 配置

### 1. 配置文件

默认配置文件为 `config.yaml`，包含以下配置项：

- **system**: 系统配置（项目路径、输出目录、日志级别、最大重试次数）
- **ai_model**: AI模型配置（API URL、API Key、模型名称、超时时间）
- **resource_manager**: 资源管理器配置（API文档和关键字库扫描模式）
- **execution**: 执行配置（Robot Framework执行选项）
- **logging**: 日志配置（各Agent日志文件路径）

### 2. 环境变量

可以通过环境变量覆盖配置：

```bash
# Windows
set AI_MODEL_API_KEY=your_api_key_here
set PROJECT_PATH=./your_project
set LOG_LEVEL=DEBUG

# Linux/Mac
export AI_MODEL_API_KEY=your_api_key_here
export PROJECT_PATH=./your_project
export LOG_LEVEL=DEBUG
```

## 使用方法

### 基本用法

```bash
# 从文件读取测试案例
python main.py --test-case test_case.txt

# 直接输入测试案例文本
python main.py --test-text "测试场景: 用户登录\n步骤1: 打开登录页面\n..."

# 指定配置文件
python main.py --config my_config.yaml --test-case test_case.txt
```

### 命令行参数

- `--config CONFIG`: 指定配置文件路径（默认: config.yaml）
- `--test-case TEST_CASE`: 指定测试案例文件路径
- `--test-text TEST_TEXT`: 直接输入测试案例文本
- `-h, --help`: 显示帮助信息

### 测试案例格式

测试案例应包含以下内容：

```
测试场景: [场景名称]

描述: [场景描述]

步骤1: [操作描述]
步骤2: [操作描述] "参数1" "参数2"
步骤3: [操作描述]

预期结果:
- [预期结果1]
- [预期结果2]
```

示例：

```
测试场景: 用户登录功能测试

描述: 验证用户能够使用正确的用户名和密码成功登录系统

步骤1: 打开登录页面
步骤2: 输入用户名 "test_user"
步骤3: 输入密码 "test_password"
步骤4: 点击登录按钮

预期结果:
- 用户成功登录
- 页面跳转到首页
- 显示欢迎消息
```

## 输出

### 执行进度

CLI会实时显示执行进度：

```
[i] 正在加载配置...
[+] 配置加载完成: config.yaml
[i] 正在初始化日志系统...
[i] 正在初始化AI模型客户端...
[!] 警告: AI模型API Key未配置
[i] 正在初始化资源管理器...
[+] 资源扫描完成: 5 API文档, 10 关键字库
[i] 正在初始化消息总线...
[i] 正在初始化Agent...
[+] 所有Agent初始化完成
[+] 系统初始化完成
```

### 执行结果摘要

执行完成后会显示结果摘要：

```
================================================================================
执行结果摘要
================================================================================
[+] 测试状态: PASS
[i] 执行时长: 15.32秒
[i] 重试次数: 1

报告文件:
  - JSON报告: output/reports/report_xxx_20231114_150000.json
  - HTML报告: output/reports/report_xxx_20231114_150000.html

统计信息:
  - return_code: 0
  - test_cases_count: 1
================================================================================
```

### 退出码

- `0`: 测试执行成功（PASS）
- `1`: 测试执行失败（FAIL）
- `2`: 测试执行错误（ERROR）
- `3`: 文件未找到
- `4`: IO错误
- `5`: 其他执行错误
- `130`: 用户中断（Ctrl+C）

## 报告

系统会生成两种格式的报告：

1. **JSON报告**: 包含完整的执行数据，适合程序处理
2. **HTML报告**: 可视化报告，适合人工查看

报告保存在 `output/reports/` 目录下。

## 日志

各Agent的日志文件保存在 `logs/` 目录下：

- `main_agent.log`: 主控Agent日志
- `execution_agent.log`: 执行Agent日志
- `analysis_agent.log`: 日志分析Agent日志
- `repair_agent.log`: 修复Agent日志

## 故障排除

### AI API连接失败

如果看到以下错误：

```
[x] Connection failed after 3 attempts
```

请检查：
1. AI_MODEL_API_KEY环境变量是否设置
2. config.yaml中的api_url是否正确
3. 网络连接是否正常

### 资源未找到

如果看到以下警告：

```
[!] 资源扫描完成: 0 API文档, 0 关键字库
```

请检查：
1. project_path配置是否正确
2. API文档和关键字库文件是否存在
3. 文件扫描模式是否匹配实际文件路径

### 测试执行失败

如果测试执行失败，系统会自动：
1. 分析失败日志
2. 生成修复方案
3. 应用修复并重新执行
4. 最多重试3次

如果达到最大重试次数仍然失败，需要人工介入。

## 示例

### 示例1: 基本使用

```bash
python main.py --test-case example_test_case.txt
```

### 示例2: 使用自定义配置

```bash
python main.py --config production.yaml --test-case test_case.txt
```

### 示例3: 直接输入测试案例

```bash
python main.py --test-text "测试场景: 快速测试
步骤1: 打开应用
步骤2: 点击按钮
预期结果: 显示成功消息"
```

### 示例4: 设置环境变量

```bash
# Windows
set AI_MODEL_API_KEY=sk-xxx
python main.py --test-case test_case.txt

# Linux/Mac
export AI_MODEL_API_KEY=sk-xxx
python main.py --test-case test_case.txt
```

## 高级用法

### 批量执行测试案例

可以编写脚本批量执行多个测试案例：

```bash
# Windows批处理
for %%f in (test_cases\*.txt) do (
    python main.py --test-case %%f
)

# Linux/Mac Shell
for file in test_cases/*.txt; do
    python main.py --test-case "$file"
done
```

### 集成到CI/CD

可以在CI/CD流程中使用CLI：

```yaml
# GitHub Actions示例
- name: Run Robot Test Automation
  run: |
    export AI_MODEL_API_KEY=${{ secrets.AI_API_KEY }}
    python main.py --test-case test_case.txt
  continue-on-error: true
```

## 更多信息

- 项目文档: [README.md](README.md)
- 设计文档: [.kiro/specs/robot-test-automation-agent/design.md](.kiro/specs/robot-test-automation-agent/design.md)
- 需求文档: [.kiro/specs/robot-test-automation-agent/requirements.md](.kiro/specs/robot-test-automation-agent/requirements.md)
