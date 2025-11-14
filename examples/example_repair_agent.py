"""示例：使用Repair Agent修复失败的测试脚本"""
import os
import sys
import tempfile

# 添加项目根目录到Python路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.agents.repair_agent import RepairAgent
from src.core.models import Task, FailureReport, ErrorType


def main():
    print("=" * 60)
    print("Repair Agent 示例")
    print("=" * 60)
    print()
    
    # 创建一个有问题的测试脚本
    failing_script = """*** Test Cases ***
Login Test
    Log    Starting login test
    Open Browser    http://example.com    chrome
    Input Text    id=username    testuser
    Input Text    id=password    testpass
    Click Button    id=login
    Should Be Equal    ${result}    success
    Close Browser
"""
    
    # 创建临时文件
    with tempfile.NamedTemporaryFile(mode='w', suffix='.robot', delete=False, encoding='utf-8') as f:
        f.write(failing_script)
        script_path = f.name
    
    print(f"创建测试脚本: {script_path}")
    print()
    print("原始脚本内容:")
    print("-" * 60)
    print(failing_script)
    print("-" * 60)
    print()
    
    try:
        # 创建Repair Agent
        agent = RepairAgent(log_file='logs/repair_agent_example.log')
        
        # 模拟一个失败报告
        failure_report = FailureReport(
            error_type=ErrorType.ASSERTION_ERROR,
            error_message="Variable '${result}' not found",
            failure_line=7,
            failure_keyword="Should Be Equal",
            root_cause="变量${result}未定义，导致断言失败",
            recommended_actions=[
                "定义${result}变量",
                "修改断言条件",
                "检查前面的步骤是否正确设置了变量"
            ]
        )
        
        print("失败报告:")
        print(f"  错误类型: {failure_report.error_type.value}")
        print(f"  错误消息: {failure_report.error_message}")
        print(f"  失败行号: {failure_report.failure_line}")
        print(f"  失败关键字: {failure_report.failure_keyword}")
        print(f"  根本原因: {failure_report.root_cause}")
        print(f"  建议操作: {', '.join(failure_report.recommended_actions)}")
        print()
        
        # 创建修复任务
        task = Task(
            task_id='repair_example_001',
            task_type='repair',
            payload={
                'failure_report': failure_report.to_dict(),
                'script_path': script_path
            }
        )
        
        print("执行修复任务...")
        print()
        
        # 执行修复
        result = agent.execute_task(task)
        
        print("修复结果:")
        print(f"  任务ID: {result.task_id}")
        print(f"  状态: {result.status}")
        
        if result.status == 'success':
            print(f"  修复策略: {result.result['repair_strategy']}")
            
            patch = result.result['script_patch']
            print(f"  修改行号: {patch['line_number']}")
            print(f"  原始内容: {patch['old_content'].strip()}")
            print(f"  修复内容: {patch['new_content'].strip()}")
            print(f"  修复说明: {patch['explanation']}")
            
            validation = result.result['validation_result']
            print(f"  验证结果: {'通过' if validation['is_valid'] else '失败'}")
            
            if validation['errors']:
                print(f"  错误: {validation['errors']}")
            if validation['warnings']:
                print(f"  警告: {validation['warnings']}")
            
            print()
            print("修复后的脚本内容:")
            print("-" * 60)
            with open(script_path, 'r', encoding='utf-8') as f:
                print(f.read())
            print("-" * 60)
            
            # 检查备份文件
            backup_path = script_path + ".backup"
            if os.path.exists(backup_path):
                print()
                print(f"✓ 备份文件已创建: {backup_path}")
                os.unlink(backup_path)
        
        elif result.status == 'error':
            print(f"  错误消息: {result.error_message}")
        
        print()
        print("=" * 60)
        print("示例完成")
        print("=" * 60)
        
    finally:
        # 清理临时文件
        if os.path.exists(script_path):
            os.unlink(script_path)


if __name__ == '__main__':
    main()
