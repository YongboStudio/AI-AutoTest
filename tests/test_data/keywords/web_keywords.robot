*** Settings ***
Documentation    Web automation keywords for testing
Library          SeleniumLibrary

*** Keywords ***
Open Login Page
    [Documentation]    Opens the login page
    [Arguments]    ${url}
    Open Browser    ${url}    chrome
    Maximize Browser Window
    Title Should Be    Login Page

Input Username
    [Documentation]    Inputs username into the username field
    [Arguments]    ${username}
    Wait Until Element Is Visible    id:username    timeout=10s
    Input Text    id:username    ${username}

Input Password
    [Documentation]    Inputs password into the password field
    [Arguments]    ${password}
    Wait Until Element Is Visible    id:password    timeout=10s
    Input Text    id:password    ${password}

Click Login Button
    [Documentation]    Clicks the login button
    Wait Until Element Is Visible    id:login-btn    timeout=10s
    Click Button    id:login-btn

Verify Welcome Message
    [Documentation]    Verifies the welcome message is displayed
    [Arguments]    ${expected_username}
    Wait Until Page Contains    欢迎, ${expected_username}    timeout=10s

Open Home Page
    [Documentation]    Opens the home page
    [Arguments]    ${url}
    Open Browser    ${url}    chrome
    Maximize Browser Window

Input Search Keyword
    [Documentation]    Inputs search keyword
    [Arguments]    ${keyword}
    Wait Until Element Is Visible    id:search-input    timeout=10s
    Input Text    id:search-input    ${keyword}

Click Search Button
    [Documentation]    Clicks the search button
    Wait Until Element Is Visible    id:search-btn    timeout=10s
    Click Button    id:search-btn

Verify Search Results
    [Documentation]    Verifies search results contain keyword
    [Arguments]    ${keyword}
    Wait Until Page Contains    ${keyword}    timeout=10s
    Page Should Contain Element    css:.product-list

Close All Browsers
    [Documentation]    Closes all open browsers
    Close All Browsers
