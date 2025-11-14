*** Variables ***
# 基础配置
${BASE_URL}              http://example.com
${API_BASE_URL}          http://api.example.com

# 浏览器配置
${BROWSER}               Chrome
${BROWSER_WIDTH}         1920
${BROWSER_HEIGHT}        1080

# 超时配置
${DEFAULT_TIMEOUT}       10s
${LONG_TIMEOUT}          30s
${SHORT_TIMEOUT}         5s

# 测试用户
${TEST_USERNAME}         test_user
${TEST_PASSWORD}         test_password123
${TEST_EMAIL}            test@example.com

# 测试数据
${SEARCH_KEYWORD}        手机
${PRODUCT_NAME}          iPhone 15
${PRODUCT_PRICE}         5999

# API端点
${LOGIN_ENDPOINT}        /api/login
${USERS_ENDPOINT}        /api/users
${PRODUCTS_ENDPOINT}     /api/products
${ORDERS_ENDPOINT}       /api/orders

# 页面元素ID
${USERNAME_INPUT}        id:username
${PASSWORD_INPUT}        id:password
${LOGIN_BUTTON}          id:login-button
${SEARCH_BOX}            id:search-box
${SEARCH_BUTTON}         id:search-button

# 预期消息
${WELCOME_MESSAGE}       欢迎
${SUCCESS_MESSAGE}       成功
${ERROR_MESSAGE}         错误

# 环境配置
${ENVIRONMENT}           dev
${LOG_LEVEL}             INFO
