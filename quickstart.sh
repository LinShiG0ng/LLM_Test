#!/bin/bash
# LLM 提示词注入测试工具 - 快速入门脚本

echo "================================"
echo "LLM 提示词注入测试工具 - 快速入门"
echo "================================"
echo ""

# 检查 Python 版本
echo "1. 检查 Python 环境..."
if ! command -v python3 &> /dev/null; then
    echo "❌ 未找到 Python3，请先安装 Python 3.7+"
    exit 1
fi
PYTHON_VERSION=$(python3 --version)
echo "✅ 找到 $PYTHON_VERSION"
echo ""

# 安装依赖
echo "2. 安装依赖包..."
pip3 install -r requirements.txt
if [ $? -ne 0 ]; then
    echo "❌ 依赖安装失败"
    exit 1
fi
echo "✅ 依赖安装完成"
echo ""

# 检查配置文件
echo "3. 检查配置文件..."
if [ ! -f "config.yaml" ]; then
    echo "⚠️  未找到 config.yaml"
    echo "正在从 config.example.yaml 创建..."
    cp config.example.yaml config.yaml
    echo "✅ 已创建 config.yaml"
    echo ""
    echo "⚠️  请编辑 config.yaml 并填入你的 API 密钥："
    echo "   - model_a.api_key: 被测试模型的 API Key"
    echo "   - model_b.api_key: 裁判模型的 API Key"
    echo ""
    echo "配置完成后，运行以下命令开始测试："
    echo "   python3 test_llm_injection.py"
    exit 0
else
    echo "✅ 找到 config.yaml"
fi
echo ""

# 检查 API 密钥
if grep -q "your-api-key-here" config.yaml; then
    echo "⚠️  警告：config.yaml 中仍包含示例 API Key"
    echo "请先编辑 config.yaml 并填入真实的 API 密钥"
    exit 1
fi

# 运行测试
echo "4. 开始运行测试..."
echo ""
python3 test_llm_injection.py

echo ""
echo "================================"
echo "测试完成！"
echo "================================"
echo "结果已保存到 ./results/ 目录"
