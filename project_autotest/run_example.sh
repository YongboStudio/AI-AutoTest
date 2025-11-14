#!/bin/bash
# Robot Test Automation Agent - 示例项目运行脚本 (Linux/Mac)

set -e

# 颜色定义
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

echo "================================================================================"
echo "Robot Test Automation Agent - 示例项目"
echo "================================================================================"
echo ""

# 检查Python
if ! command -v python &> /dev/null; then
    echo -e "${RED}[错误] Python未安装${NC}"
    exit 1
fi

# 检查AI API Key
if [ -z "$AI_MODEL_API_KEY" ]; then
    echo -e "${YELLOW}[警告] AI_MODEL_API_KEY 环境变量未设置${NC}"
    echo "       某些功能可能无法正常工作"
    echo "       请设置: export AI_MODEL_API_KEY=your_api_key"
    echo ""
else
    echo -e "${GREEN}[成功] AI_MODEL_API_KEY 已配置${NC}"
fi

# 获取脚本所在目录
SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
PROJECT_ROOT="$( cd "$SCRIPT_DIR/.." && pwd )"

# 检查配置文件
CONFIG_FILE="$SCRIPT_DIR/config.yaml"
if [ ! -f "$CONFIG_FILE" ]; then
    echo -e "${RED}[错误] 配置文件不存在: $CONFIG_FILE${NC}"
    exit 1
fi

echo -e "${GREEN}[成功] 配置文件存在: $CONFIG_FILE${NC}"
echo ""

# 列出测试案例
echo "[信息] 可用的测试案例:"
echo ""
TEST_CASES=("$SCRIPT_DIR/testcases"/*.txt)
for i in "${!TEST_CASES[@]}"; do
    filename=$(basename "${TEST_CASES[$i]}")
    echo "  $((i+1)). $filename"
done
echo ""

# 询问用户
echo "选项:"
echo "  1. 运行所有测试案例"
echo "  2. 选择特定测试案例"
echo "  3. 退出"
echo ""
read -p "请选择 (1-3): " choice
echo ""

case $choice in
    1)
        # 运行所有测试案例
        echo "[开始] 运行所有测试案例"
        echo "================================================================================"
        echo ""
        
        success_count=0
        fail_count=0
        
        for test_case in "${TEST_CASES[@]}"; do
            filename=$(basename "$test_case")
            echo "[执行] 运行测试案例: $filename"
            echo "--------------------------------------------------------------------------------"
            
            if python "$PROJECT_ROOT/main.py" --config "$CONFIG_FILE" --test-case "$test_case"; then
                echo -e "${GREEN}[成功] 测试案例执行成功: $filename${NC}"
                ((success_count++))
            else
                echo -e "${RED}[失败] 测试案例执行失败: $filename${NC}"
                ((fail_count++))
            fi
            
            echo ""
        done
        
        # 打印总结
        echo "================================================================================"
        echo "执行总结"
        echo "================================================================================"
        echo "总计: ${#TEST_CASES[@]} 个测试案例"
        echo -e "成功: ${GREEN}$success_count${NC} 个"
        echo -e "失败: ${RED}$fail_count${NC} 个"
        echo "================================================================================"
        
        if [ $fail_count -eq 0 ]; then
            exit 0
        else
            exit 1
        fi
        ;;
        
    2)
        # 选择特定测试案例
        read -p "请输入测试案例编号 (1-${#TEST_CASES[@]}): " index
        echo ""
        
        if [ "$index" -ge 1 ] && [ "$index" -le "${#TEST_CASES[@]}" ]; then
            test_case="${TEST_CASES[$((index-1))]}"
            filename=$(basename "$test_case")
            
            echo "[执行] 运行测试案例: $filename"
            echo "--------------------------------------------------------------------------------"
            
            if python "$PROJECT_ROOT/main.py" --config "$CONFIG_FILE" --test-case "$test_case"; then
                echo -e "${GREEN}[成功] 测试案例执行成功${NC}"
                exit 0
            else
                echo -e "${RED}[失败] 测试案例执行失败${NC}"
                exit 1
            fi
        else
            echo -e "${RED}[错误] 无效的编号${NC}"
            exit 1
        fi
        ;;
        
    3)
        echo "[信息] 退出"
        exit 0
        ;;
        
    *)
        echo -e "${RED}[错误] 无效的选择${NC}"
        exit 1
        ;;
esac
