*** Settings ***
Documentation    Web自动化测试关键字库
Library          SeleniumLibrary

*** Variables ***
${BROWSER}       Chrome
${TIMEOUT}       10s

*** Keywords ***
Open Login Page
    [Documentation]    打开登录页面
    [Arguments]    ${url}=http://example.com/login
    Open Browser    ${url}    ${BROWSER}
    Maximize Browser Window
    Wait Until Page Contains Element    id:username    ${TIMEOUT}

Input Username
    [Documentation]    输入用户名
    [Arguments]    ${username}
    Wait Until Element Is Visible    id:username    ${TIMEOUT}
    Input Text    id:username    ${username}

Input Password
    [Documentation]    输入密码
    [Arguments]    ${password}
    Wait Until Element Is Visible    id:password    ${TIMEOUT}
    SeleniumLibrary.Input Password    id:password    ${password}

Click Login Button
    [Documentation]    点击登录按钮
    Wait Until Element Is Visible    id:login-button    ${TIMEOUT}
    Click Button    id:login-button

Verify Welcome Message
    [Documentation]    验证欢迎消息
    [Arguments]    ${expected_message}
    Wait Until Page Contains    ${expected_message}    ${TIMEOUT}
    Page Should Contain    ${expected_message}

Open Home Page
    [Documentation]    打开首页
    [Arguments]    ${url}=http://example.com
    Open Browser    ${url}    ${BROWSER}
    Maximize Browser Window
    Wait Until Page Contains Element    id:search-box    ${TIMEOUT}

Input Search Keyword
    [Documentation]    输入搜索关键词
    [Arguments]    ${keyword}
    Wait Until Element Is Visible    id:search-box    ${TIMEOUT}
    Input Text    id:search-box    ${keyword}

Click Search Button
    [Documentation]    点击搜索按钮
    Wait Until Element Is Visible    id:search-button    ${TIMEOUT}
    Click Button    id:search-button

Verify Search Results
    [Documentation]    验证搜索结果
    [Arguments]    ${keyword}
    Wait Until Page Contains Element    class:search-results    ${TIMEOUT}
    Page Should Contain    ${keyword}
    ${count}=    Get Element Count    class:product-item
    Should Be True    ${count} >= 3    搜索结果少于3个

Open Registration Page
    [Documentation]    打开注册页面
    [Arguments]    ${url}=http://example.com/register
    Open Browser    ${url}    ${BROWSER}
    Maximize Browser Window
    Wait Until Page Contains Element    id:reg-username    ${TIMEOUT}

Input Registration Info
    [Documentation]    填写注册信息
    [Arguments]    ${username}    ${email}    ${password}
    Wait Until Element Is Visible    id:reg-username    ${TIMEOUT}
    Input Text    id:reg-username    ${username}
    Input Text    id:reg-email    ${email}
    SeleniumLibrary.Input Password    id:reg-password    ${password}
    SeleniumLibrary.Input Password    id:reg-password-confirm    ${password}
    Select Checkbox    id:agree-terms

Click Register Button
    [Documentation]    点击注册按钮
    Wait Until Element Is Visible    id:register-button    ${TIMEOUT}
    Click Button    id:register-button

Verify Registration Success
    [Documentation]    验证注册成功
    Wait Until Page Contains    注册成功    ${TIMEOUT}
    Page Should Contain    欢迎加入

Wait For Element
    [Documentation]    等待元素出现
    [Arguments]    ${locator}    ${timeout}=${TIMEOUT}
    Wait Until Element Is Visible    ${locator}    ${timeout}

Wait For Page Load
    [Documentation]    等待页面加载完成
    [Arguments]    ${timeout}=${TIMEOUT}
    Wait Until Page Does Not Contain Element    class:loading-spinner    ${timeout}

Close All Browsers
    [Documentation]    关闭所有浏览器
    Close All Browsers

Take Screenshot On Failure
    [Documentation]    失败时截图
    [Arguments]    ${filename}=failure_screenshot
    Capture Page Screenshot    ${filename}.png
