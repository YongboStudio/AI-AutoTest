@echo off
REM Robot Test Automation Agent - 示例项目运行脚本 (Windows)

setlocal enabledelayedexpansion

echo ================================================================================
echo Robot Test Automation Agent - 示例项目
echo ================================================================================
echo.

REM 检查Python
python --version >nul 2>&1
if errorlevel 1 (
    echo [错误] Python未安装
    exit /b 1
)

REM 检查AI API Key
if "%AI_MODEL_API_KEY%"=="" (
    echo [警告] AI_MODEL_API_KEY 环境变量未设置
    echo        某些功能可能无法正常工作
    echo        请设置: set AI_MODEL_API_KEY=your_api_key
    echo.
) else (
    echo [成功] AI_MODEL_API_KEY 已配置
)

REM 获取脚本所在目录
set SCRIPT_DIR=%~dp0
set PROJECT_ROOT=%SCRIPT_DIR%..

REM 检查配置文件
set CONFIG_FILE=%SCRIPT_DIR%config.yaml
if not exist "%CONFIG_FILE%" (
    echo [错误] 配置文件不存在: %CONFIG_FILE%
    exit /b 1
)

echo [成功] 配置文件存在: %CONFIG_FILE%
echo.

REM 列出测试案例
echo [信息] 可用的测试案例:
echo.

set count=0
for %%f in ("%SCRIPT_DIR%testcases\*.txt") do (
    set /a count+=1
    echo   !count!. %%~nxf
    set "test_case_!count!=%%f"
)

echo.

REM 询问用户
echo 选项:
echo   1. 运行所有测试案例
echo   2. 选择特定测试案例
echo   3. 退出
echo.

set /p choice="请选择 (1-3): "
echo.

if "%choice%"=="1" (
    REM 运行所有测试案例
    echo [开始] 运行所有测试案例
    echo ================================================================================
    echo.
    
    set success_count=0
    set fail_count=0
    
    for %%f in ("%SCRIPT_DIR%testcases\*.txt") do (
        echo [执行] 运行测试案例: %%~nxf
        echo --------------------------------------------------------------------------------
        
        python "%PROJECT_ROOT%\main.py" --config "%CONFIG_FILE%" --test-case "%%f"
        
        if errorlevel 1 (
            echo [失败] 测试案例执行失败: %%~nxf
            set /a fail_count+=1
        ) else (
            echo [成功] 测试案例执行成功: %%~nxf
            set /a success_count+=1
        )
        
        echo.
    )
    
    REM 打印总结
    echo ================================================================================
    echo 执行总结
    echo ================================================================================
    echo 总计: %count% 个测试案例
    echo 成功: !success_count! 个
    echo 失败: !fail_count! 个
    echo ================================================================================
    
    if !fail_count! equ 0 (
        exit /b 0
    ) else (
        exit /b 1
    )
    
) else if "%choice%"=="2" (
    REM 选择特定测试案例
    set /p index="请输入测试案例编号 (1-%count%): "
    echo.
    
    if !index! geq 1 if !index! leq %count% (
        set test_case=!test_case_%index%!
        
        for %%f in ("!test_case!") do (
            echo [执行] 运行测试案例: %%~nxf
            echo --------------------------------------------------------------------------------
            
            python "%PROJECT_ROOT%\main.py" --config "%CONFIG_FILE%" --test-case "!test_case!"
            
            if errorlevel 1 (
                echo [失败] 测试案例执行失败
                exit /b 1
            ) else (
                echo [成功] 测试案例执行成功
                exit /b 0
            )
        )
    ) else (
        echo [错误] 无效的编号
        exit /b 1
    )
    
) else if "%choice%"=="3" (
    echo [信息] 退出
    exit /b 0
    
) else (
    echo [错误] 无效的选择
    exit /b 1
)
