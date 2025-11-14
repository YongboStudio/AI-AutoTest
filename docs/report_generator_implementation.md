# Report Generator 实现文档

## 概述

Report Generator（报告生成器）是Robot Test Automation Agent系统的报告生成模块，负责生成JSON和HTML格式的测试执行报告。

## 实现的功能

### 1. JSON格式报告生成

- 生成结构化的JSON报告，包含完整的测试执行信息
- 支持序列化所有测试相关数据（测试场景、脚本、执行结果、修复操作等）
- 包含报告元数据、统计信息和时间戳

### 2. HTML格式报告生成

- 使用Jinja2模板引擎生成美观的HTML报告
- 包含响应式设计和现代化UI样式
- 支持可视化展示（成功率饼图、统计卡片等）
- 包含完整的测试信息展示（测试案例、脚本、执行结果、修复操作）

### 3. 核心特性

- **自动目录创建**：自动创建输出目录
- **灵活的参数**：支持可选的测试场景、脚本、修复操作等参数
- **统一接口**：提供`generate_reports()`方法同时生成JSON和HTML报告
- **时间戳管理**：自动生成带时间戳的文件名，避免覆盖
- **中文支持**：完整支持中文内容的显示和保存

## 文件结构

```
src/core/report_generator.py    # 报告生成器核心实现
templates/report_template.html  # HTML报告模板
examples/example_report_generator.py  # 使用示例
tests/test_report_generator.py  # 单元测试
```

## 使用方法

### 基本使用

```python
from src.core.report_generator import ReportGenerator
from src.core.models import ExecutionResult

# 创建报告生成器
report_gen = ReportGenerator(output_dir="./output/reports")

# 生成JSON报告
json_path = report_gen.generate_json_report(
    execution_result=execution_result,
    test_case="原始测试案例文本",
    retry_count=0
)

# 生成HTML报告
html_path = report_gen.generate_html_report(
    execution_result=execution_result,
    test_case="原始测试案例文本",
    test_scenario=test_scenario,
    generated_script=robot_script,
    retry_count=0
)

# 同时生成两种格式
reports = report_gen.generate_reports(
    execution_result=execution_result,
    test_case="原始测试案例文本",
    test_scenario=test_scenario,
    generated_script=robot_script,
    repair_actions=repair_actions,
    retry_count=2
)
```

### 运行示例

```bash
# 运行示例程序
python examples/example_report_generator.py

# 运行测试
python -m pytest tests/test_report_generator.py -v
```

## JSON报告结构

```json
{
  "report_metadata": {
    "report_id": "report_test_001",
    "generated_at": "2025-11-14T14:44:58.310269",
    "report_version": "1.0"
  },
  "test_case": {
    "original_text": "测试案例文本",
    "scenario": { /* TestScenario对象 */ }
  },
  "generated_script": {
    "file_path": "脚本路径",
    "content": "脚本内容",
    "test_cases": [ /* RobotTestCase列表 */ ]
  },
  "execution_results": { /* ExecutionResult对象 */ },
  "repair_actions": [ /* 修复操作列表 */ ],
  "statistics": {
    "start_time": "开始时间",
    "end_time": "结束时间",
    "duration": 5.5,
    "status": "PASS",
    "retry_count": 0,
    "success_rate": 1.0
  }
}
```

## HTML报告特性

### 视觉设计

- **现代化UI**：使用渐变色、卡片式布局、圆角设计
- **状态标识**：通过颜色区分PASS/FAIL/ERROR状态
- **响应式布局**：自适应不同屏幕尺寸

### 内容展示

1. **头部区域**：报告标题、状态徽章、元数据
2. **统计卡片**：执行状态、时长、重试次数、成功率
3. **成功率图表**：SVG饼图可视化展示
4. **测试案例**：原始测试案例文本和解析后的场景
5. **生成脚本**：Robot Framework脚本内容
6. **执行结果**：详细的执行日志和错误信息
7. **修复操作**：失败分析和修复补丁信息

### 样式特点

- 使用系统字体栈，确保跨平台一致性
- 代码块使用深色主题，提高可读性
- 错误信息使用红色背景高亮显示
- 成功信息使用绿色背景高亮显示
- 修复操作使用黄色背景标识

## 依赖项

- `jinja2>=3.1`：模板引擎
- `pyyaml>=6.0`：YAML配置支持（间接依赖）

## 测试覆盖

- ✅ JSON报告生成
- ✅ HTML报告生成
- ✅ 同时生成两种格式
- ✅ 包含修复操作的报告
- ✅ 输出目录自动创建

## 注意事项

1. **编码问题**：所有文件使用UTF-8编码，确保中文正确显示
2. **文件命名**：使用时间戳避免文件名冲突
3. **模板路径**：模板文件必须位于`templates/`目录
4. **数据序列化**：repair_actions中的对象需要转换为字典

## 未来改进

- [ ] 支持更多图表类型（柱状图、折线图）
- [ ] 支持报告主题自定义
- [ ] 支持PDF格式导出
- [ ] 支持报告数据的历史对比
- [ ] 支持报告的邮件发送功能
