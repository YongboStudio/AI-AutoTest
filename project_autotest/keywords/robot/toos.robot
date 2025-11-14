*** Settings ***
Documentation    通用关键字库
Library          DateTime
Library          String
Library          Collections

*** Keywords ***
Wait For Response
    [Documentation]    等待响应（模拟延迟）
    [Arguments]    ${seconds}=1
    Sleep    ${seconds}

Log Test Info
    [Documentation]    记录测试信息
    [Arguments]    ${message}
    Log    ${message}    INFO

Log Error
    [Documentation]    记录错误信息
    [Arguments]    ${message}
    Log    ${message}    ERROR

Generate Random String
    [Documentation]    生成随机字符串
    [Arguments]    ${length}=10
    ${random_string}=    String.Generate Random String    ${length}    [LETTERS][NUMBERS]
    [Return]    ${random_string}

Generate Timestamp
    [Documentation]    生成时间戳
    ${timestamp}=    Get Current Date    result_format=%Y%m%d%H%M%S
    [Return]    ${timestamp}

Generate Random Email
    [Documentation]    生成随机邮箱地址
    ${random}=    Generate Random String    8
    ${email}=    Set Variable    test_${random}@example.com
    [Return]    ${email}

Generate Random Username
    [Documentation]    生成随机用户名
    ${random}=    Generate Random String    8
    ${username}=    Set Variable    user_${random}
    [Return]    ${username}

Create Test Data Dictionary
    [Documentation]    创建测试数据字典
    [Arguments]    @{key_value_pairs}
    ${dict}=    Create Dictionary    @{key_value_pairs}
    [Return]    ${dict}

Verify String Contains
    [Documentation]    验证字符串包含指定内容
    [Arguments]    ${string}    ${substring}
    Should Contain    ${string}    ${substring}

Verify String Equals
    [Documentation]    验证字符串相等
    [Arguments]    ${actual}    ${expected}
    Should Be Equal As Strings    ${actual}    ${expected}

Verify Number Equals
    [Documentation]    验证数字相等
    [Arguments]    ${actual}    ${expected}
    Should Be Equal As Numbers    ${actual}    ${expected}

Verify Number Greater Than
    [Documentation]    验证数字大于指定值
    [Arguments]    ${actual}    ${expected}
    Should Be True    ${actual} > ${expected}

Verify List Contains
    [Documentation]    验证列表包含指定元素
    [Arguments]    ${list}    ${item}
    List Should Contain Value    ${list}    ${item}

Verify List Length
    [Documentation]    验证列表长度
    [Arguments]    ${list}    ${expected_length}
    ${length}=    Get Length    ${list}
    Should Be Equal As Numbers    ${length}    ${expected_length}

Convert String To Integer
    [Documentation]    将字符串转换为整数
    [Arguments]    ${string}
    ${integer}=    Convert To Integer    ${string}
    [Return]    ${integer}

Convert String To Number
    [Documentation]    将字符串转换为数字
    [Arguments]    ${string}
    ${number}=    Convert To Number    ${string}
    [Return]    ${number}

Format Date
    [Documentation]    格式化日期
    [Arguments]    ${date}    ${format}=%Y-%m-%d
    ${formatted}=    Convert Date    ${date}    result_format=${format}
    [Return]    ${formatted}

Get Current Timestamp
    [Documentation]    获取当前时间戳（ISO格式）
    ${timestamp}=    Get Current Date    result_format=%Y-%m-%dT%H:%M:%SZ
    [Return]    ${timestamp}

Sleep Seconds
    [Documentation]    休眠指定秒数
    [Arguments]    ${seconds}
    Sleep    ${seconds}

Repeat Keyword Until Success
    [Documentation]    重复执行关键字直到成功
    [Arguments]    ${keyword}    ${max_attempts}=3    @{args}
    FOR    ${i}    IN RANGE    ${max_attempts}
        ${status}=    Run Keyword And Return Status    ${keyword}    @{args}
        Exit For Loop If    ${status}
        Sleep    1s
    END
    Run Keyword    ${keyword}    @{args}
