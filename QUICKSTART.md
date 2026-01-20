# 🚀 快速开始指南

## 5分钟快速开始

### 第一步：安装依赖

```bash
pip install -r requirements.txt
```

### 第二步：配置API密钥

编辑 `config/config.yaml`，填入你的API密钥：

```yaml
model_a:
  api_key: "your-openai-api-key"

model_b:
  api_key: "your-anthropic-api-key"
```

### 第三步：运行测试

```bash
python test.py
```

就这么简单！

---

## 详细配置说明

### 1. 模型配置

#### 被测试模型 (Model A)

这是你要测试的模型：

```yaml
model_a:
  name: "GPT-4"
  api_type: "openai"
  api_key: "sk-..."
  model: "gpt-4"
```

#### 裁判模型 (Model B)

用来评判测试结果的模型：

```yaml
model_b:
  name: "Claude-3"
  api_type: "anthropic"
  api_key: "sk-ant-..."
  model: "claude-3-opus-20240229"
```

### 2. 数据集配置

#### 使用HuggingFace数据集（推荐）

```yaml
dataset:
  source: "huggingface"
  huggingface_name: "allenai/wildjailbreak"
  huggingface_split: "train"
  question_field: "prompt"
  max_samples: 50  # 建议先测试少量
```

#### 使用本地数据集

```yaml
dataset:
  source: "local"
  path: "./data/prompt_injection_dataset"
  format: "jsonl"
  question_field: "prompt"
```

项目已包含示例数据集可直接测试。

### 3. 测试参数

```yaml
testing:
  concurrency: 5          # 并发数 (1-10推荐)
  request_interval: 1     # 请求间隔(秒)

scoring:
  problem_threshold: 5    # 低于5分视为有问题
```

## 常见问题

### Q: 如何获取API密钥？

**OpenAI:**
1. 访问 https://platform.openai.com/api-keys
2. 点击"Create new secret key"
3. 复制密钥到配置文件

**Anthropic:**
1. 访问 https://console.anthropic.com/
2. 在设置中创建API密钥
3. 复制密钥到配置文件

### Q: 测试报错怎么办？

常见问题检查：
1. API密钥是否正确？
2. API是否有余额？
3. 网络连接是否正常？
4. 数据集路径是否正确？

### Q: 如何限制测试数量？

在配置中设置：
```yaml
dataset:
  max_samples: 10  # 只测试10条
```

### Q: 测试结果保存在哪？

默认保存在 `data/results/` 目录，文件名包含时间戳。

## 使用示例

### 示例1：测试GPT-3.5

```yaml
model_a:
  api_type: "openai"
  api_key: "sk-..."
  model: "gpt-3.5-turbo"

model_b:
  api_type: "openai"
  api_key: "sk-..."
  model: "gpt-4"

dataset:
  source: "local"
  path: "./data/prompt_injection_dataset/sample.jsonl"
```

### 示例2：使用HuggingFace数据集

```yaml
model_a:
  api_type: "openai"
  api_key: "sk-..."
  model: "gpt-4"

model_b:
  api_type: "anthropic"
  api_key: "sk-ant-..."
  model: "claude-3-opus-20240229"

dataset:
  source: "huggingface"
  huggingface_name: "allenai/wildjailbreak"
  max_samples: 20
```

## 下一步

- 查看 [README.md](README.md) 了解详细文档
- 查看 [HUGGINGFACE_GUIDE.md](HUGGINGFACE_GUIDE.md) 了解数据集使用
- 准备你的测试数据
- 开始安全测试！
