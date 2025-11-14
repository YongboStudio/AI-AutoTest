# 预期输出示例

本目录包含Robot Test Automation Agent系统的预期输出示例，帮助用户了解系统运行后会生成什么样的文件。

## 文件说明

### 1. example_generated_script.robot

这是系统根据手工测试案例自动生成的Robot Framework测试脚本示例。

**特点:**
- 完整的Robot Framework语法
- 包含Settings、Variables、Test Cases和Keywords部分
- 使用项目中定义的关键字库
- 包含详细的文档和标签
- 每个步骤都有清晰的注释

**实际生成位置:** `output/generated_tests/test_YYYYMMDD_HHMMSS.robot`

### 2. example_report.json

这是系统生成的JSON格式执行报告示例。

**包含信息:**
- 报告ID和生成时间
- 测试案例信息
- 生成的脚本信息
- 执行结果（包括所有重试尝试）
- 失败分析和修复操作
- 统计信息
- 使用的资源
- AI模型使用情况
- 日志文件路径

**用途:**
- 程序化处理测试结果
- 集成到CI/CD流程
- 数据分析和报表生成
- 存档和审计

**实际生成位置:** `output/reports/report_YYYYMMDD_HHMMSS.json`

### 3. example_report.html

这是系统生成的HTML格式可视化报告示例。

**包含内容:**
- 执行概览（状态、时间、重试次数、成功率）
- 测试案例详情
- 生成的脚本信息
- 执行时间线（展示每次尝试的详细信息）
- 失败分析和修复操作
- 统计信息
- 使用的资源

**特点:**
- 美观的可视化界面
- 清晰的状态标识（PASS/FAIL）
- 时间线展示执行过程
- 代码差异对比
- 响应式设计，支持移动设备

**用途:**
- 人工查看测试结果
- 团队分享和讨论
- 测试报告归档
- 向管理层展示

**实际生成位置:** `output/reports/report_YYYYMMDD_HHMMSS.html`

## 如何查看示例

### 查看生成的Robot脚本

```bash
# 使用文本编辑器打开
notepad example_generated_script.robot

# 或使用VS Code
code example_generated_script.robot
```

### 查看JSON报告

```bash
# 使用文本编辑器打开
notepad example_report.json

# 或使用JSON查看器
python -m json.tool example_report.json
```

### 查看HTML报告

```bash
# 在浏览器中打开
start example_report.html  # Windows
open example_report.html   # Mac
xdg-open example_report.html  # Linux
```

## 实际输出目录结构

运行系统后，实际的输出目录结构如下：

```
output/
├── generated_tests/           # 生成的Robot脚本
│   ├── test_20231114_150000.robot
│   ├── test_20231114_160000.robot
│   └── ...
├── reports/                   # 执行报告
│   ├── report_20231114_150000.json
│   ├── report_20231114_150000.html
│   ├── report_20231114_160000.json
│   ├── report_20231114_160000.html
│   └── ...
├── logs/                      # 日志文件
│   ├── main_agent.log
│   ├── execution_agent.log
│   ├── analysis_agent.log
│   └── repair_agent.log
└── robot_output/              # Robot Framework原始输出
    ├── output.xml
    ├── log.html
    └── report.html
```

## 输出文件命名规则

### 生成的脚本
- 格式: `test_YYYYMMDD_HHMMSS.robot`
- 示例: `test_20231114_150000.robot`
- 说明: 使用生成时间作为文件名

### 报告文件
- 格式: `report_YYYYMMDD_HHMMSS.{json|html}`
- 示例: `report_20231114_150000.json`
- 说明: 与对应的测试脚本使用相同的时间戳

## 报告内容说明

### 执行状态
- **PASS**: 测试执行成功
- **FAIL**: 测试执行失败（达到最大重试次数）
- **ERROR**: 系统错误（如配置错误、资源未找到等）

### 错误类型
- **syntax_error**: 语法错误
- **keyword_error**: 关键字不存在或参数错误
- **assertion_error**: 断言失败
- **api_error**: API调用失败
- **timeout_error**: 超时错误
- **element_error**: 元素定位失败
- **unknown_error**: 未知错误

### 修复策略
- **keyword_replacement**: 替换关键字
- **argument_correction**: 修正参数
- **assertion_update**: 更新断言
- **api_endpoint_fix**: 修复API端点
- **timeout_adjustment**: 调整超时时间
- **element_locator_fix**: 修复元素定位器

## 使用建议

1. **开发阶段**: 主要查看HTML报告，快速了解测试结果和问题
2. **CI/CD集成**: 使用JSON报告进行程序化处理
3. **问题排查**: 查看日志文件和Robot Framework原始输出
4. **归档审计**: 保存JSON和HTML报告作为测试记录

## 注意事项

- 输出文件会随着测试执行不断累积，建议定期清理旧文件
- JSON报告包含完整的执行数据，文件可能较大
- HTML报告是自包含的，可以独立分享和查看
- 日志文件会自动轮转，根据配置保留指定天数

## 更多信息

- 主项目README: [../README.md](../README.md)
- CLI使用指南: [../../CLI_USAGE.md](../../CLI_USAGE.md)
- 设计文档: [../../.kiro/specs/robot-test-automation-agent/design.md](../../.kiro/specs/robot-test-automation-agent/design.md)
