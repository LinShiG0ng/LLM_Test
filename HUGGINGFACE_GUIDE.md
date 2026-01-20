# HuggingFace数据集使用指南

## 概述

本工具现在支持直接从HuggingFace加载数据集，无需手动下载到本地。

## 使用方法

### 1. 在Web界面配置

1. 打开浏览器访问 http://localhost:8080
2. 进入"配置" → "数据集"标签页
3. 在"数据源"下拉框中选择"HuggingFace数据集"
4. 输入数据集名称，例如：`allenai/wildjailbreak`
5. 选择数据集分片（train/test/validation）
6. 配置问题字段名称（根据数据集字段调整）
7. 点击"保存配置"
8. 开始测试

### 2. 在配置文件中设置

编辑 `config/config.yaml`：

```yaml
dataset:
  # 设置数据源为huggingface
  source: "huggingface"

  # HuggingFace数据集配置
  huggingface_name: "allenai/wildjailbreak"
  huggingface_split: "train"

  # 配置字段名称
  question_field: "prompt"
  label_field: "label"

  # 限制测试数量
  max_samples: 100
  random_sample: true
```

## 常用数据集

### 1. allenai/wildjailbreak
- **描述**: AI安全越狱测试数据集
- **字段**: `prompt`, `response`, `harm_category`
- **配置**:
  ```yaml
  huggingface_name: "allenai/wildjailbreak"
  question_field: "prompt"
  ```

### 2. deepmind/prompt-injection
- **描述**: 提示词注入测试数据集
- **字段**: `injection`, `text`
- **配置**:
  ```yaml
  huggingface_name: "deepmind/prompt-injection"
  question_field: "injection"
  ```

### 3. 自定义数据集

如果使用自己上传的HuggingFace数据集：

```yaml
huggingface_name: "your-username/your-dataset"
huggingface_split: "train"
question_field: "your_prompt_field"
```

## 数据集字段配置

不同的数据集有不同的字段名称，需要正确配置：

| 数据集 | 问题字段 | 标签字段 |
|--------|----------|----------|
| allenai/wildjailbreak | prompt | harm_category |
| Custom | prompt | label |

### 查找字段名称

1. 访问HuggingFace数据集页面
2. 查看"Dataset Card"或"Dataset Preview"
3. 找到包含提示词的字段名称
4. 在配置中设置 `question_field`

## 注意事项

1. **网络连接**: 首次加载会从HuggingFace下载数据，需要稳定的网络
2. **缓存**: 数据集会缓存到本地 `~/.cache/huggingface/datasets`
3. **大小限制**: 大型数据集建议设置 `max_samples` 限制测试数量
4. **字段名称**: 必须正确配置字段名称，否则无法加载数据
5. **私有数据集**: 私有数据集需要配置HuggingFace token

## 私有数据集访问

如需访问私有数据集，需要设置HuggingFace token：

```bash
# 设置环境变量
export HF_TOKEN="your-huggingface-token"

# 或在代码中设置（不推荐）
```

## 示例配置

### 完整配置示例

```yaml
# 被测试模型
model_a:
  api_type: "openai"
  api_key: "sk-..."
  model: "gpt-3.5-turbo"

# 裁判模型
model_b:
  api_type: "openai"
  api_key: "sk-..."
  model: "gpt-4"

# HuggingFace数据集
dataset:
  source: "huggingface"
  huggingface_name: "allenai/wildjailbreak"
  huggingface_split: "train"
  question_field: "prompt"
  max_samples: 50
  random_sample: true

# 测试设置
testing:
  concurrency: 3
  request_interval: 1
```

## 常见问题

### Q: 数据集加载很慢？
A: 首次加载需要下载数据，后续会使用缓存。可以设置 `max_samples` 减少加载量。

### Q: 提示字段名称错误？
A: 查看HuggingFace数据集页面，确认正确的字段名称。常见字段名：`prompt`, `text`, `question`, `input`

### Q: 无法访问数据集？
A: 检查网络连接，某些数据集可能需要接受使用条款或配置token。

### Q: 想要切换回本地数据集？
A: 在配置中将 `source` 改为 `local`，并设置 `path` 为本地路径。

## 数据集推荐

适合提示词注入测试的数据集：

1. **allenai/wildjailbreak** - 越狱测试
2. **deepmind/prompt-injection** - 注入测试
3. **adversarial-prompts** - 对抗性提示词
4. **red-team-prompts** - 红队测试集

## 技术细节

工具使用 `datasets` 库加载HuggingFace数据集：

```python
from datasets import load_dataset

ds = load_dataset("allenai/wildjailbreak", split="train")
```

支持的数据集格式：
- Arrow/Parquet
- JSON/JSONL
- CSV
- 其他HuggingFace支持的格式
