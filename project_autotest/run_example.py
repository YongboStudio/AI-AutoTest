#!/usr/bin/env python
"""
Robot Test Automation Agent - 示例项目运行脚本

此脚本演示如何运行示例项目中的所有测试案例
"""

import os
import sys
import subprocess
from pathlib import Path

# 添加项目根目录到Python路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))


def print_banner():
    """打印横幅"""
    print("=" * 80)
    print("Robot Test Automation Agent - 示例项目")
    print("=" * 80)
    print()


def check_environment():
    """检查环境配置"""
    print("[检查] 验证环境配置...")
    
    # 检查AI API Key
    api_key = os.environ.get('AI_MODEL_API_KEY')
    if not api_key:
        print("[警告] AI_MODEL_API_KEY 环境变量未设置")
        print("       某些功能可能无法正常工作")
        print("       请设置: export AI_MODEL_API_KEY=your_api_key")
        print()
    else:
        print("[成功] AI_MODEL_API_KEY 已配置")
    
    # 检查配置文件
    config_file = Path(__file__).parent / "config.yaml"
    if config_file.exists():
        print(f"[成功] 配置文件存在: {config_file}")
    else:
        print(f"[错误] 配置文件不存在: {config_file}")
        return False
    
    print()
    return True


def list_test_cases():
    """列出所有测试案例"""
    test_cases_dir = Path(__file__).parent / "testcases"
    test_cases = sorted(test_cases_dir.glob("*.txt"))
    
    print(f"[信息] 找到 {len(test_cases)} 个测试案例:")
    print()
    
    for i, test_case in enumerate(test_cases, 1):
        print(f"  {i}. {test_case.name}")
    
    print()
    return test_cases


def run_test_case(test_case_path, config_path):
    """运行单个测试案例"""
    print(f"[执行] 运行测试案例: {test_case_path.name}")
    print("-" * 80)
    
    # 构建命令
    cmd = [
        sys.executable,
        str(project_root / "main.py"),
        "--config", str(config_path),
        "--test-case", str(test_case_path)
    ]
    
    try:
        # 运行命令
        result = subprocess.run(
            cmd,
            cwd=str(project_root),
            capture_output=False,
            text=True
        )
        
        print("-" * 80)
        
        if result.returncode == 0:
            print(f"[成功] 测试案例执行成功: {test_case_path.name}")
        else:
            print(f"[失败] 测试案例执行失败: {test_case_path.name} (退出码: {result.returncode})")
        
        print()
        return result.returncode == 0
        
    except Exception as e:
        print(f"[错误] 执行失败: {str(e)}")
        print()
        return False


def run_all_tests():
    """运行所有测试案例"""
    print_banner()
    
    # 检查环境
    if not check_environment():
        print("[错误] 环境检查失败，退出")
        return 1
    
    # 列出测试案例
    test_cases = list_test_cases()
    
    if not test_cases:
        print("[错误] 未找到测试案例")
        return 1
    
    # 询问用户
    print("选项:")
    print("  1. 运行所有测试案例")
    print("  2. 选择特定测试案例")
    print("  3. 退出")
    print()
    
    choice = input("请选择 (1-3): ").strip()
    print()
    
    config_path = Path(__file__).parent / "config.yaml"
    
    if choice == "1":
        # 运行所有测试案例
        print("[开始] 运行所有测试案例")
        print("=" * 80)
        print()
        
        success_count = 0
        fail_count = 0
        
        for test_case in test_cases:
            if run_test_case(test_case, config_path):
                success_count += 1
            else:
                fail_count += 1
        
        # 打印总结
        print("=" * 80)
        print("执行总结")
        print("=" * 80)
        print(f"总计: {len(test_cases)} 个测试案例")
        print(f"成功: {success_count} 个")
        print(f"失败: {fail_count} 个")
        print("=" * 80)
        
        return 0 if fail_count == 0 else 1
        
    elif choice == "2":
        # 选择特定测试案例
        print("请输入测试案例编号 (1-{}): ".format(len(test_cases)), end="")
        try:
            index = int(input().strip()) - 1
            if 0 <= index < len(test_cases):
                test_case = test_cases[index]
                print()
                success = run_test_case(test_case, config_path)
                return 0 if success else 1
            else:
                print("[错误] 无效的编号")
                return 1
        except ValueError:
            print("[错误] 无效的输入")
            return 1
    
    elif choice == "3":
        print("[信息] 退出")
        return 0
    
    else:
        print("[错误] 无效的选择")
        return 1


def main():
    """主函数"""
    try:
        return run_all_tests()
    except KeyboardInterrupt:
        print()
        print("[信息] 用户中断")
        return 130
    except Exception as e:
        print(f"[错误] 未预期的错误: {str(e)}")
        import traceback
        traceback.print_exc()
        return 1


if __name__ == "__main__":
    sys.exit(main())
