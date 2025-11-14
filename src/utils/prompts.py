"""Prompt模板定义"""


GENERATE_ROBOT_SCRIPT_PROMPT = """你是一个Robot Framework测试脚本生成专家。请根据以下信息生成一个完整的Robot Framework测试脚本。

## 测试场景
{scenario}

## 可用的关键字
{keywords}

## API文档
{api_docs}

## 要求
1. 生成完整的Robot Framework格式的测试脚本
2. 使用提供的关键字库中的关键字
3. 确保语法正确，可以直接执行
4. 包含必要的测试用例结构（*** Test Cases ***）
5. 如果需要调用API，使用提供的API文档中的端点和参数
6. 添加适当的断言来验证预期结果

请直接输出Robot Framework脚本，不要包含其他解释文字。
"""


ANALYZE_FAILURE_PROMPT = """你是一个测试失败分析专家。请分析以下测试失败的日志，找出根本原因。

## 测试脚本
{script}

## 失败日志
{log}

## 要求
1. 识别失败的具体原因
2. 定位失败的行号和关键字
3. 分析为什么会失败
4. 提供详细的根因分析

请以JSON格式输出分析结果：
{{
    "error_type": "错误类型（syntax_error/keyword_error/assertion_error/api_error等）",
    "failure_line": 失败的行号,
    "failure_keyword": "失败的关键字",
    "root_cause": "根本原因的详细描述",
    "recommended_actions": ["建议的修复动作1", "建议的修复动作2"]
}}
"""


SUGGEST_FIX_PROMPT = """你是一个测试脚本修复专家。请根据失败报告生成修复方案。

## 失败报告
错误类型: {error_type}
错误消息: {error_message}
失败行号: {failure_line}
失败关键字: {failure_keyword}
根本原因: {root_cause}

## 当前脚本
{script}

## 可用资源
关键字: {keywords}
API端点: {api_endpoints}

## 要求
1. 生成具体的修复方案
2. 指定需要修改的行号
3. 提供修改前后的内容对比
4. 确保修复后的脚本语法正确

请以JSON格式输出修复方案：
{{
    "strategy": "修复策略（keyword_replacement/argument_correction/assertion_update等）",
    "line_number": 需要修改的行号,
    "old_content": "原始内容",
    "new_content": "修复后的内容",
    "explanation": "修复说明"
}}
"""


def build_generate_script_prompt(scenario: str, keywords: list, api_docs: list) -> str:
    """构建生成脚本的prompt"""
    keywords_str = "\n".join([f"- {kw}" for kw in keywords[:50]])  # 限制关键字数量
    api_docs_str = "\n".join([f"- {api}" for api in api_docs[:20]])  # 限制API数量
    
    return GENERATE_ROBOT_SCRIPT_PROMPT.format(
        scenario=scenario,
        keywords=keywords_str if keywords_str else "无可用关键字",
        api_docs=api_docs_str if api_docs_str else "无API文档"
    )


def build_analyze_failure_prompt(script: str, log: str) -> str:
    """构建分析失败的prompt"""
    return ANALYZE_FAILURE_PROMPT.format(
        script=script[:2000],  # 限制脚本长度
        log=log[:3000]  # 限制日志长度
    )


def build_suggest_fix_prompt(failure_report: dict, script: str, 
                             keywords: list, api_endpoints: list) -> str:
    """构建建议修复的prompt"""
    keywords_str = ", ".join(keywords[:30])
    api_str = ", ".join(api_endpoints[:20])
    
    return SUGGEST_FIX_PROMPT.format(
        error_type=failure_report.get('error_type', 'unknown'),
        error_message=failure_report.get('error_message', ''),
        failure_line=failure_report.get('failure_line', 0),
        failure_keyword=failure_report.get('failure_keyword', ''),
        root_cause=failure_report.get('root_cause', ''),
        script=script[:2000],
        keywords=keywords_str if keywords_str else "无",
        api_endpoints=api_str if api_str else "无"
    )
