*** Settings ***
Documentation    自动生成的测试脚本 - 用户登录功能测试
Library          SeleniumLibrary
Resource         ../../keywords/common.robot
Resource         ../../resources/variables.robot

*** Variables ***
${LOGIN_URL}     http://example.com/login
${USERNAME}      test_user
${PASSWORD}      test_password123

*** Test Cases ***
用户登录功能测试
    [Documentation]    验证用户能够使用正确的用户名和密码成功登录系统
    [Tags]    login    smoke
    
    Log Test Info    开始执行用户登录测试
    
    # 步骤1: 打开登录页面
    Open Login Page    ${LOGIN_URL}
    
    # 步骤2: 输入用户名
    Input Username    ${USERNAME}
    
    # 步骤3: 输入密码
    Input Password    ${PASSWORD}
    
    # 步骤4: 点击登录按钮
    Click Login Button
    
    # 步骤5: 等待页面跳转
    Wait For Page Load
    
    # 验证预期结果
    # 预期结果1: 用户成功登录
    Location Should Be    http://example.com/home
    
    # 预期结果2: 页面跳转到首页
    Page Should Contain Element    id:home-page
    
    # 预期结果3: 页面显示欢迎消息
    Verify Welcome Message    欢迎, ${USERNAME}
    
    # 预期结果4: 登录按钮变为退出按钮
    Page Should Contain Element    id:logout-button
    
    Log Test Info    用户登录测试执行完成
    
    [Teardown]    Close All Browsers

*** Keywords ***
# 此处可以添加测试特定的自定义关键字
