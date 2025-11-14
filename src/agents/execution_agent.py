"""Execution Agent - 负责加载和执行RobotFramework测试"""

import os
import tempfile
from typing import Optional
from pathlib import Path

try:
    from robot.parsing import get_model
    from robot.errors import DataError
    from robot import run

    ROBOT_AVAILABLE = True
except ImportError:
    # 如果robot framework未安装，定义占位符
    get_model = None
    DataError = Exception
    run = None
    ROBOT_AVAILABLE = False

from .base_agent import BaseAgent
from ..core.models import Task, TaskResult, RobotScript, ValidationResult, TestLog, ExecutionResult


class ExecutionAgent(BaseAgent):
    """执行Agent - 负责加载、验证和执行Robot脚本"""

    def __init__(
        self, agent_id: str = "execution_agent", log_file: Optional[str] = None
    ):
        super().__init__(agent_id, log_file)
        self._check_robot_framework()

    def _check_robot_framework(self) -> None:
        """检查Robot Framework是否已安装"""
        if not ROBOT_AVAILABLE:
            self.logger.warning(
                "Robot Framework not installed. "
                "Install it with: pip install robotframework"
            )

    def execute_task(self, task: Task) -> TaskResult:
        """
        执行任务的主入口

        Args:
            task: Task对象，payload应包含script_path和可选的output_dir

        Returns:
            TaskResult对象，payload包含ExecutionResult
        """
        from datetime import datetime
        from ..core.models import ExecutionResult

        try:
            # 提取任务参数
            script_path = task.payload.get("script_path")
            if not script_path:
                return TaskResult(
                    task_id=task.task_id,
                    status="error",
                    error_message="Missing 'script_path' in task payload",
                )

            output_dir = task.payload.get("output_dir")
            
            # 记录开始时间
            start_time = datetime.now()
            self.logger.info(f"Starting test execution for: {script_path}")

            # 步骤1: 加载脚本
            script = self.load_robot_script(script_path)

            # 步骤2: 验证语法
            validation_result = self.validate_syntax(script)

            if not validation_result.is_valid:
                # 验证失败，返回错误结果
                end_time = datetime.now()
                duration = (end_time - start_time).total_seconds()
                
                execution_result = ExecutionResult(
                    test_id=task.task_id,
                    status="ERROR",
                    start_time=start_time,
                    end_time=end_time,
                    duration=duration,
                    test_log=TestLog(),
                    statistics={
                        "validation_errors": validation_result.errors,
                        "validation_warnings": validation_result.warnings,
                    }
                )
                
                return TaskResult(
                    task_id=task.task_id,
                    status="failure",
                    result={"execution_result": execution_result.to_dict()},
                    error_message=f"Script validation failed: {', '.join(validation_result.errors)}",
                )

            # 步骤3: 如果验证通过，执行测试
            # 如果没有指定output_dir，创建临时目录
            if output_dir is None:
                import tempfile
                output_dir = tempfile.mkdtemp(prefix="robot_output_")
                self.logger.info(f"Created temporary output directory: {output_dir}")
            
            self.logger.info("Validation passed, executing Robot test...")
            return_code = self.run_robot_test(script, output_dir)

            # 步骤4: 捕获日志
            test_log = self.capture_logs(output_dir, return_code)

            # 记录结束时间
            end_time = datetime.now()
            duration = (end_time - start_time).total_seconds()

            # 步骤5: 构建ExecutionResult对象
            # 根据return_code确定状态
            if return_code == 0:
                status = "PASS"
            else:
                status = "FAIL"

            execution_result = ExecutionResult(
                test_id=task.task_id,
                status=status,
                start_time=start_time,
                end_time=end_time,
                duration=duration,
                test_log=test_log,
                statistics={
                    "return_code": return_code,
                    "test_cases_count": len(script.test_cases),
                    "output_directory": output_dir,
                }
            )

            # 步骤6: 返回TaskResult，payload包含ExecutionResult
            self.logger.info(f"Test execution completed with status: {status} (duration: {duration:.2f}s)")
            
            return TaskResult(
                task_id=task.task_id,
                status="success" if return_code == 0 else "failure",
                result={"execution_result": execution_result.to_dict()},
            )

        except Exception as e:
            # 捕获所有异常并返回错误TaskResult
            self._log_error(e, f"task {task.task_id}")
            
            # 尝试构建一个基本的ExecutionResult
            end_time = datetime.now()
            duration = (end_time - start_time).total_seconds() if 'start_time' in locals() else 0
            
            execution_result = ExecutionResult(
                test_id=task.task_id,
                status="ERROR",
                start_time=start_time if 'start_time' in locals() else datetime.now(),
                end_time=end_time,
                duration=duration,
                test_log=TestLog(),
                statistics={"error": str(e)}
            )
            
            return TaskResult(
                task_id=task.task_id,
                status="error",
                result={"execution_result": execution_result.to_dict()},
                error_message=str(e)
            )

    def load_robot_script(self, script_path: str) -> RobotScript:
        """
        加载Robot脚本文件

        Args:
            script_path: Robot脚本文件路径

        Returns:
            RobotScript对象

        Raises:
            FileNotFoundError: 文件不存在
            IOError: 文件读取失败
        """
        self.logger.info(f"Loading Robot script from: {script_path}")

        # 验证文件路径
        path = Path(script_path)
        if not path.exists():
            error_msg = f"Robot script file not found: {script_path}"
            self.logger.error(error_msg)
            raise FileNotFoundError(error_msg)

        if not path.is_file():
            error_msg = f"Path is not a file: {script_path}"
            self.logger.error(error_msg)
            raise IOError(error_msg)

        # 读取文件内容
        try:
            with open(script_path, "r", encoding="utf-8") as f:
                content = f.read()

            self.logger.info(f"Successfully loaded script, size: {len(content)} bytes")

            # 创建RobotScript对象
            robot_script = RobotScript(file_path=str(path.absolute()), content=content)

            return robot_script

        except UnicodeDecodeError as e:
            error_msg = f"Failed to decode file (encoding issue): {script_path}"
            self.logger.error(error_msg)
            raise IOError(error_msg) from e
        except Exception as e:
            error_msg = f"Failed to read Robot script: {script_path}"
            self.logger.error(error_msg)
            self._log_error(e, "load_robot_script")
            raise IOError(error_msg) from e

    def validate_syntax(self, script: RobotScript) -> ValidationResult:
        """
        验证Robot脚本语法

        Args:
            script: RobotScript对象

        Returns:
            ValidationResult对象，包含验证结果和错误信息
        """
        self.logger.info(f"Validating syntax for script: {script.file_path}")

        errors = []
        warnings = []

        # 检查Robot Framework是否可用
        if not ROBOT_AVAILABLE:
            error_msg = "Robot Framework is not installed"
            self.logger.error(error_msg)
            errors.append(error_msg)
            return ValidationResult(is_valid=False, errors=errors, warnings=warnings)

        # 检查脚本内容是否为空
        if not script.content or not script.content.strip():
            error_msg = "Script content is empty"
            self.logger.warning(error_msg)
            warnings.append(error_msg)
            return ValidationResult(
                is_valid=False, errors=[error_msg], warnings=warnings
            )

        try:
            # 使用robot.parsing.get_model解析脚本
            # 如果文件路径存在，直接解析文件
            if os.path.exists(script.file_path):
                model = get_model(script.file_path)
            else:
                # 如果文件不存在，创建临时文件进行解析
                import tempfile

                with tempfile.NamedTemporaryFile(
                    mode="w", suffix=".robot", delete=False, encoding="utf-8"
                ) as tmp_file:
                    tmp_file.write(script.content)
                    tmp_path = tmp_file.name

                try:
                    model = get_model(tmp_path)
                finally:
                    # 清理临时文件
                    try:
                        os.unlink(tmp_path)
                    except:
                        pass

            # 提取测试用例信息并更新RobotScript对象
            from ..core.models import RobotTestCase, RobotStep

            test_cases = []
            for section in model.sections:
                # 查找测试用例部分
                if section.__class__.__name__ == "TestCaseSection":
                    for test in section.body:
                        if hasattr(test, "name") and test.name:
                            # 提取测试步骤
                            steps = []
                            if hasattr(test, "body"):
                                for idx, item in enumerate(test.body):
                                    if hasattr(item, "name"):
                                        keyword = item.name
                                        args = (
                                            list(item.args)
                                            if hasattr(item, "args")
                                            else []
                                        )
                                        line_no = (
                                            item.lineno
                                            if hasattr(item, "lineno")
                                            else 0
                                        )
                                        steps.append(
                                            RobotStep(
                                                keyword=keyword,
                                                arguments=args,
                                                line_number=line_no,
                                            )
                                        )

                            # 提取标签
                            tags = []
                            if hasattr(test, "tags"):
                                tags = [
                                    tag.name
                                    for tag in test.tags
                                    if hasattr(tag, "name")
                                ]

                            test_cases.append(
                                RobotTestCase(name=test.name, tags=tags, steps=steps)
                            )

            # 更新RobotScript对象
            script.test_cases = test_cases

            # 检查是否有测试用例
            if len(test_cases) == 0:
                warning_msg = "No test cases found in the script"
                self.logger.warning(warning_msg)
                warnings.append(warning_msg)

            # 解析成功
            self.logger.info(
                f"Script syntax validation passed, found {len(test_cases)} test case(s)"
            )
            return ValidationResult(is_valid=True, errors=[], warnings=warnings)

        except DataError as e:
            # Robot Framework解析错误
            error_msg = f"Robot Framework parsing error: {str(e)}"
            self.logger.error(error_msg)
            errors.append(error_msg)
            return ValidationResult(is_valid=False, errors=errors, warnings=warnings)

        except Exception as e:
            # 其他未预期的错误
            error_msg = f"Unexpected error during validation: {str(e)}"
            self.logger.error(error_msg)
            self._log_error(e, "validate_syntax")
            errors.append(error_msg)
            return ValidationResult(is_valid=False, errors=errors, warnings=warnings)

    def run_robot_test(self, script: RobotScript, output_dir: Optional[str] = None) -> int:
        """
        运行Robot测试

        Args:
            script: RobotScript对象
            output_dir: 输出目录路径，如果为None则使用临时目录

        Returns:
            返回码：0表示成功，非0表示失败

        Raises:
            RuntimeError: Robot Framework不可用或执行失败
        """
        self.logger.info(f"Running Robot test: {script.file_path}")

        # 检查Robot Framework是否可用
        if not ROBOT_AVAILABLE or run is None:
            error_msg = "Robot Framework is not installed"
            self.logger.error(error_msg)
            raise RuntimeError(error_msg)

        # 确定输出目录
        if output_dir is None:
            # 创建临时输出目录
            output_dir = tempfile.mkdtemp(prefix="robot_output_")
            self.logger.info(f"Using temporary output directory: {output_dir}")
        else:
            # 确保输出目录存在
            os.makedirs(output_dir, exist_ok=True)
            self.logger.info(f"Using output directory: {output_dir}")

        try:
            # 配置Robot Framework执行参数
            # outputdir: 指定输出目录
            # loglevel: 设置为DEBUG以获取详细日志
            return_code = run(
                script.file_path,
                outputdir=output_dir,
                loglevel="DEBUG"
            )

            # 记录执行结果
            if return_code == 0:
                self.logger.info(f"Robot test execution succeeded (return code: {return_code})")
            else:
                self.logger.warning(f"Robot test execution failed (return code: {return_code})")

            return return_code

        except Exception as e:
            error_msg = f"Failed to execute Robot test: {str(e)}"
            self.logger.error(error_msg)
            self._log_error(e, "run_robot_test")
            raise RuntimeError(error_msg) from e

    def capture_logs(self, output_dir: str, return_code: int = 0) -> "TestLog":
        """
        捕获测试执行日志

        Args:
            output_dir: Robot Framework输出目录路径
            return_code: 测试执行返回码

        Returns:
            TestLog对象，包含所有日志内容

        Raises:
            IOError: 读取日志文件失败
        """
        from ..core.models import TestLog

        self.logger.info(f"Capturing logs from output directory: {output_dir}")

        # 初始化日志内容
        output_xml = ""
        log_html = ""
        report_html = ""
        stdout = ""
        stderr = ""

        # 定义标准输出文件路径
        output_xml_path = os.path.join(output_dir, "output.xml")
        log_html_path = os.path.join(output_dir, "log.html")
        report_html_path = os.path.join(output_dir, "report.html")

        # 读取 output.xml 文件
        if os.path.exists(output_xml_path):
            try:
                with open(output_xml_path, "r", encoding="utf-8") as f:
                    output_xml = f.read()
                self.logger.info(f"Successfully read output.xml ({len(output_xml)} bytes)")
            except Exception as e:
                error_msg = f"Failed to read output.xml: {str(e)}"
                self.logger.warning(error_msg)
                self._log_error(e, "capture_logs - output.xml")
        else:
            self.logger.warning(f"output.xml not found at: {output_xml_path}")

        # 读取 log.html 文件
        if os.path.exists(log_html_path):
            try:
                with open(log_html_path, "r", encoding="utf-8") as f:
                    log_html = f.read()
                self.logger.info(f"Successfully read log.html ({len(log_html)} bytes)")
            except Exception as e:
                error_msg = f"Failed to read log.html: {str(e)}"
                self.logger.warning(error_msg)
                self._log_error(e, "capture_logs - log.html")
        else:
            self.logger.warning(f"log.html not found at: {log_html_path}")

        # 读取 report.html 文件
        if os.path.exists(report_html_path):
            try:
                with open(report_html_path, "r", encoding="utf-8") as f:
                    report_html = f.read()
                self.logger.info(f"Successfully read report.html ({len(report_html)} bytes)")
            except Exception as e:
                error_msg = f"Failed to read report.html: {str(e)}"
                self.logger.warning(error_msg)
                self._log_error(e, "capture_logs - report.html")
        else:
            self.logger.warning(f"report.html not found at: {report_html_path}")

        # 注意：stdout 和 stderr 的捕获需要在 run_robot_test 方法中使用 subprocess 或 io.StringIO
        # 当前实现中，robot.run() 直接输出到控制台，这里暂时留空
        # 如果需要捕获 stdout/stderr，需要修改 run_robot_test 方法使用 subprocess.run
        # 或者使用 contextlib.redirect_stdout/redirect_stderr

        # 构建 TestLog 对象
        test_log = TestLog(
            output_xml=output_xml,
            log_html=log_html,
            report_html=report_html,
            stdout=stdout,
            stderr=stderr,
            return_code=return_code
        )

        self.logger.info("Log capture completed")
        return test_log
