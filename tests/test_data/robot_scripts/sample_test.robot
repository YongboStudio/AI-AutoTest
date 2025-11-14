*** Settings ***
Documentation    Sample Robot Framework test
Library          ../keywords/api_keywords.py

*** Variables ***
${BASE_URL}    http://example.com

*** Test Cases ***
Test User Login API
    [Documentation]    Test user login API endpoint
    Set Base URL    ${BASE_URL}
    ${response}=    Send POST Request    /api/login    json={"username": "test_user", "password": "test_password"}
    Verify Response Status Code    200
    Verify Response Contains Field    token
    Verify Response Contains Field    user_id

Test Get User Info
    [Documentation]    Test get user information API
    Set Base URL    ${BASE_URL}
    Send GET Request    /api/users/123
    Verify Response Status Code    200
    Verify Response Contains Field    username
    Verify Response Field Value    username    John Doe
