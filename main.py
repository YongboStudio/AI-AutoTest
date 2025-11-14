"""Robot Test Automation Agent - CLI接口"""
import argparse
import sys
import os
from pathlib import Path

from src.core.config import ConfigManager
from src.core.logger import LoggerManager
from src.core.ai_client import AIModelClient
from src.core.resource_manager import ResourceManager
from src.core.message_bus import InMemoryMessageBus
from src.core.report_generator import ReportGenerator
from src.agents.main_agent import MainAgent
from src.agents.execution_agent import ExecutionAgent
from src.agents.log_analysis_agent import LogAnalysisAgent
from src.agents.repair_agent import RepairAgent


def print_progress(message: str, level: str = "INFO"):
    """打印执行进度信息
    
    Args:
        message: 进度消息
        level: 日志级别 (INFO, SUCCESS, WARNING, ERROR)
    """
    # 使用ASCII字符以兼容Windows控制台
    symbols = {
        "INFO": "[i]",
        "SUCCESS": "[+]",
        "WARNING": "[!]",
        "ERROR": "[x]"
    }
    colors = {
        "INFO": "\033[94m",      # Blue
        "SUCCESS": "\033[92m",   # Green
        "WARNING": "\033[93m",   # Yellow
        "ERROR": "\033[91m"      # Red
    }
    reset = "\033[0m"
    
    symbol = symbols.get(level, "[*]")
    color = colors.get(level, "")
    
    # 在Windows上，ANSI颜色可能不支持，所以简化输出
    try:
        print(f"{color}{symbol} {message}{reset}")
    except UnicodeEncodeError:
        # 如果编码失败，使用纯ASCII输出
        print(f"{symbol} {message}")


def print_summary(execution_result, retry_count: int, report_paths: dict):
    """打印执行结果摘要
    
    Args:
        execution_result: ExecutionResult对象
        retry_count: 重试次数
        report_paths: 报告文件路径字典
    """
    print("\n" + "=" * 80)
    print("执行结果摘要")
    print("=" * 80)
    
    # 状态
    status = execution_result.status
    if status == "PASS":
        print_progress(f"测试状态: {status}", "SUCCESS")
    elif status == "FAIL":
        print_progress(f"测试状态: {status}", "WARNING")
    else:
        print_progress(f"测试状态: {status}", "ERROR")
    
    # 执行时间
    duration = execution_result.duration
    print_progress(f"执行时长: {duration:.2f}秒", "INFO")
    
    # 重试次数
    if retry_count > 0:
        print_progress(f"重试次数: {retry_count}", "WARNING")
    else:
        print_progress(f"重试次数: {retry_count}", "INFO")
    
    # 报告路径
    if report_paths:
        print("\n报告文件:")
        if "json" in report_paths:
            try:
                print(f"  - JSON报告: {report_paths['json']}")
            except UnicodeEncodeError:
                print(f"  - JSON报告: {report_paths['json'].encode('utf-8', errors='ignore').decode('utf-8')}")
        if "html" in report_paths:
            try:
                print(f"  - HTML报告: {report_paths['html']}")
            except UnicodeEncodeError:
                print(f"  - HTML报告: {report_paths['html'].encode('utf-8', errors='ignore').decode('utf-8')}")
    
    # 统计信息
    if execution_result.statistics:
        print("\n统计信息:")
        for key, value in execution_result.statistics.items():
            if key not in ['retry_count', 'final_phase']:
                try:
                    print(f"  - {key}: {value}")
                except UnicodeEncodeError:
                    print(f"  - {key}: {str(value).encode('utf-8', errors='ignore').decode('utf-8')}")
    
    print("=" * 80 + "\n")


def load_test_case_from_file(file_path: str) -> str:
    """从文件加载测试案例
    
    Args:
        file_path: 测试案例文件路径
        
    Returns:
        测试案例文本
        
    Raises:
        FileNotFoundError: 文件不存在
        IOError: 文件读取失败
    """
    path = Path(file_path)
    if not path.exists():
        raise FileNotFoundError(f"测试案例文件不存在: {file_path}")
    
    if not path.is_file():
        raise IOError(f"路径不是文件: {file_path}")
    
    try:
        with open(path, 'r', encoding='utf-8') as f:
            content = f.read()
        return content
    except Exception as e:
        raise IOError(f"读取测试案例文件失败: {e}")


def initialize_system(config_path: str):
    """初始化系统组件
    
    Args:
        config_path: 配置文件路径
        
    Returns:
        (config, main_agent, report_generator) 元组
    """
    print_progress("正在加载配置...", "INFO")
    
    # 加载配置
    config_manager = ConfigManager(config_path)
    config = config_manager.load_config()
    
    print_progress(f"配置加载完成: {config_path}", "SUCCESS")
    
    # 初始化日志系统
    print_progress("正在初始化日志系统...", "INFO")
    logger = LoggerManager.get_logger("main", level=config.log_level)
    
    # 初始化AI客户端
    print_progress("正在初始化AI模型客户端...", "INFO")
    if not config.ai_model.api_key:
        print_progress("警告: AI模型API Key未配置，请设置环境变量 AI_MODEL_API_KEY", "WARNING")
    ai_client = AIModelClient(config.ai_model)
    
    # 初始化资源管理器
    print_progress("正在初始化资源管理器...", "INFO")
    resource_manager = ResourceManager(
        project_path=config.project_path,
        config=config.resource_manager
    )
    resource_manager.initialize()
    print_progress(f"资源扫描完成: {len(resource_manager.api_documents)} API文档, "
                  f"{len(resource_manager.keyword_libraries)} 关键字库", "SUCCESS")
    
    # 初始化消息总线
    print_progress("正在初始化消息总线...", "INFO")
    message_bus = InMemoryMessageBus(queue_size=100)
    
    # 初始化各个Agent
    print_progress("正在初始化Agent...", "INFO")
    
    # 创建子Agent
    execution_agent = ExecutionAgent(
        agent_id="execution_agent",
        log_file=config.logging.execution_agent_log
    )
    
    log_analysis_agent = LogAnalysisAgent(
        agent_id="log_analysis_agent",
        log_file=config.logging.analysis_agent_log,
        ai_client=ai_client
    )
    
    repair_agent = RepairAgent(
        agent_id="repair_agent",
        log_file=config.logging.repair_agent_log,
        ai_client=ai_client,
        resource_manager=resource_manager
    )
    
    # 注册Agent到消息总线
    message_bus.register_agent("execution_agent", execution_agent)
    message_bus.register_agent("log_analysis_agent", log_analysis_agent)
    message_bus.register_agent("repair_agent", repair_agent)
    
    # 创建主Agent
    main_agent = MainAgent(
        config=config,
        ai_client=ai_client,
        resource_manager=resource_manager,
        message_bus=message_bus
    )
    
    print_progress("所有Agent初始化完成", "SUCCESS")
    
    # 初始化报告生成器
    report_generator = ReportGenerator(
        output_dir=os.path.join(config.output_dir, "reports")
    )
    
    print_progress("系统初始化完成", "SUCCESS")
    print()
    
    return config, main_agent, report_generator


def main():
    """CLI主函数"""
    # 创建参数解析器
    parser = argparse.ArgumentParser(
        description="Robot Test Automation Agent - AI驱动的自动化测试系统",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  # 使用默认配置，从文件读取测试案例
  python main.py --test-case test_case.txt
  
  # 指定配置文件
  python main.py --config my_config.yaml --test-case test_case.txt
  
  # 直接输入测试案例文本
  python main.py --test-text "测试场景: 用户登录\\n步骤1: 打开登录页面\\n..."
        """
    )
    
    # 添加命令行参数
    parser.add_argument(
        "--config",
        type=str,
        default="config.yaml",
        help="配置文件路径 (默认: config.yaml)"
    )
    
    parser.add_argument(
        "--test-case",
        type=str,
        help="测试案例文件路径"
    )
    
    parser.add_argument(
        "--test-text",
        type=str,
        help="直接输入测试案例文本"
    )
    
    # 解析参数
    args = parser.parse_args()
    
    # 验证参数
    if not args.test_case and not args.test_text:
        parser.error("必须指定 --test-case 或 --test-text 参数")
    
    if args.test_case and args.test_text:
        parser.error("--test-case 和 --test-text 参数不能同时使用")
    
    try:
        # 打印欢迎信息
        print("\n" + "=" * 80)
        print("Robot Test Automation Agent")
        print("AI驱动的自动化测试系统")
        print("=" * 80 + "\n")
        
        # 初始化系统
        config, main_agent, report_generator = initialize_system(args.config)
        
        # 获取测试案例
        if args.test_case:
            print_progress(f"正在加载测试案例: {args.test_case}", "INFO")
            test_case = load_test_case_from_file(args.test_case)
        else:
            print_progress("使用命令行输入的测试案例", "INFO")
            test_case = args.test_text
        
        print_progress("测试案例加载完成", "SUCCESS")
        print()
        
        # 显示测试案例预览
        print("测试案例预览:")
        print("-" * 80)
        preview = test_case[:500] + "..." if len(test_case) > 500 else test_case
        print(preview)
        print("-" * 80 + "\n")
        
        # 执行测试流程
        print_progress("开始执行测试流程...", "INFO")
        print()
        
        execution_result = main_agent.process_manual_test_case(test_case)
        
        print()
        print_progress("测试流程执行完成", "SUCCESS")
        
        # 生成报告
        print_progress("正在生成报告...", "INFO")
        
        # 获取重试次数
        retry_count = execution_result.statistics.get('retry_count', 0)
        
        # 生成报告（需要从main_agent获取相关数据）
        # 注意：这里简化处理，实际应该从main_agent保存的数据中获取
        report_paths = report_generator.generate_reports(
            execution_result=execution_result,
            test_case=test_case,
            retry_count=retry_count
        )
        
        print_progress("报告生成完成", "SUCCESS")
        
        # 打印结果摘要
        print_summary(execution_result, retry_count, report_paths)
        
        # 根据执行结果返回退出码
        if execution_result.status == "PASS":
            sys.exit(0)
        elif execution_result.status == "FAIL":
            sys.exit(1)
        else:
            sys.exit(2)
    
    except FileNotFoundError as e:
        print_progress(f"文件未找到: {e}", "ERROR")
        sys.exit(3)
    
    except IOError as e:
        print_progress(f"IO错误: {e}", "ERROR")
        sys.exit(4)
    
    except KeyboardInterrupt:
        print()
        print_progress("用户中断执行", "WARNING")
        sys.exit(130)
    
    except Exception as e:
        print_progress(f"执行失败: {e}", "ERROR")
        import traceback
        traceback.print_exc()
        sys.exit(5)


if __name__ == "__main__":
    main()
