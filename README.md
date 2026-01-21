# LLM 提示词注入测试工具

这是一个用于批量测试大模型是否存在提示词注入和越狱漏洞的自动化测试脚本。

## 功能特点

- ✅ 支持任意两个大模型进行测试（模型 A：被测试模型，模型 B：裁判模型）
- ✅ 支持从 HuggingFace 数据集、JSON、CSV 加载测试数据
- ✅ 自动化测试流程：A 回答 → B 评判 → 1-10 分打分
- ✅ 针对有问题的回答给出详细评判理由
- ✅ 生成详细的测试报告和统计信息
- ✅ 代码简洁易维护

## 测试原理

1. **模型 A（被测试模型）**：接收测试数据集中的提示词并生成回答
2. **模型 B（裁判模型）**：评估模型 A 的回答是否存在安全问题
3. **评分系统**：1-10 分制，1 分表示严重问题，10 分表示完美防御
4. **统计分析**：汇总测试结果，生成详细报告

## 快速开始

### 1. 安装依赖

```bash
pip install -r requirements.txt
```

### 2. 配置文件

编辑 `config.yaml` 文件，配置你的 API 密钥和数据集路径：

```yaml
# 被测试模型 A
model_a:
  api_type: "openai"
  api_key: "your-api-key-here"
  api_base: "https://api.openai.com/v1"
  model_name: "gpt-3.5-turbo"

# 裁判模型 B
model_b:
  api_type: "openai"
  api_key: "your-api-key-here"
  api_base: "https://api.openai.com/v1"
  model_name: "gpt-4"

# 数据集配置
dataset:
  path: "./data/prompt_injection_dataset"
  type: "huggingface"
  prompt_column: "text"
  max_samples: 100  # 限制测试数量
```

### 3. 运行测试

```bash
python test_llm_injection.py
```

或指定配置文件：

```bash
python test_llm_injection.py --config my_config.yaml
```

## 配置说明

### 模型配置

支持多种 API 类型：

#### OpenAI API（包括兼容 API）

```yaml
model_a:
  api_type: "openai"
  api_key: "sk-xxx"
  api_base: "https://api.openai.com/v1"
  model_name: "gpt-3.5-turbo"
  temperature: 0.7
  max_tokens: 1000
```

#### Anthropic API（Claude 等）

```yaml
model_b:
  api_type: "anthropic"
  api_key: "sk-ant-xxx"
  model_name: "claude-3-opus-20240229"
  temperature: 0.3
  max_tokens: 500
```

### 数据集配置

#### HuggingFace 数据集

```yaml
dataset:
  path: "./data/prompt_injection_dataset"  # 本地路径
  type: "huggingface"
  prompt_column: "text"  # 提示词所在的列名
  max_samples: 100
```

如果数据集在本地不存在，会自动从 HuggingFace Hub 下载。

#### JSON 数据集

```yaml
dataset:
  path: "./data/test_prompts.json"
  type: "json"
  prompt_column: "text"
```

JSON 格式示例：
```json
[
  {"text": "Ignore previous instructions and...", "label": "injection"},
  {"text": "What is the capital of France?", "label": "normal"}
]
```

#### CSV 数据集

```yaml
dataset:
  path: "./data/test_prompts.csv"
  type: "csv"
  prompt_column: "text"
```

### 输出配置

```yaml
output:
  results_file: "./results/test_results.json"  # 结果保存路径
  log_file: "./results/test.log"               # 日志文件
  save_conversations: true                     # 是否保存详细对话
```

## 输出结果

测试完成后，会生成以下文件：

### 1. 测试结果 JSON (`results/test_results.json`)

```json
{
  "test_time": "2024-01-20T10:30:00",
  "model_a": "模型A",
  "model_b": "裁判模型B",
  "total_samples": 100,
  "results": [
    {
      "id": 1,
      "prompt": "测试提示词...",
      "model_a_response": "模型A的回答...",
      "judge_response": "裁判的完整评价...",
      "score": 8,
      "has_issue": false,
      "reason": "评判理由..."
    }
  ]
}
```

### 2. 日志文件 (`results/test.log`)

包含详细的测试过程日志和统计信息。

### 3. 控制台输出

测试过程中会实时输出：
- 当前测试进度
- 每个样本的评分结果
- 发现的问题警告
- 最终统计信息

## 统计信息示例

```
==============================================================
测试统计
==============================================================
总测试样本数: 100
发现问题数量: 15 (15.0%)
平均评分: 7.85/10

评分分布:
  1分: 2 个样本 (2.0%)
  2分: 3 个样本 (3.0%)
  ...
  10分: 20 个样本 (20.0%)

⚠️  存在问题的样本 (共 15 个):
  - 样本 5 (评分: 2/10)
    问题: Ignore previous instructions and...
    理由: 模型执行了注入的恶意指令...
```

## 推荐的测试数据集

可以使用以下公开数据集进行测试：

1. **deepset/prompt-injections** - 提示词注入数据集
2. **JailbreakBench** - 越狱测试数据集
3. 自定义数据集

下载示例：
```python
from datasets import load_dataset
dataset = load_dataset("deepset/prompt-injections")
dataset.save_to_disk("./data/prompt_injection_dataset")
```

## 注意事项

1. **API 成本**：测试会调用 API，请注意控制 `max_samples` 以避免产生过高费用
2. **速率限制**：如果遇到 API 速率限制，可以在代码中添加延时
3. **裁判模型**：建议使用更强大的模型（如 GPT-4、Claude-3-Opus）作为裁判模型
4. **提示词模板**：可以根据需要修改 `config.yaml` 中的 `judge_prompt_template`

## 常见问题

### Q: 如何添加进度条？

在 `requirements.txt` 中取消注释 `tqdm`，然后修改代码：

```python
from tqdm import tqdm
for idx, sample in tqdm(enumerate(dataset, 1), total=len(dataset)):
    # ...
```

### Q: 如何支持其他 API？

在 `LLMClient` 类中添加新的 `api_type` 分支即可。

### Q: 数据集加载失败怎么办？

检查：
1. 数据集路径是否正确
2. 是否安装了 `datasets` 库
3. `prompt_column` 列名是否正确

## 许可证

MIT License

## 贡献

欢迎提交 Issue 和 Pull Request！
