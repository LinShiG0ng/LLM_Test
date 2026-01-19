"""
LLM客户端封装
支持多种大模型API: OpenAI, Anthropic, Azure等
"""
import time
import requests
from typing import Dict, Any, Optional
from abc import ABC, abstractmethod


class BaseLLMClient(ABC):
    """LLM客户端基类"""

    def __init__(self, config: Dict[str, Any]):
        """
        初始化LLM客户端

        Args:
            config: 模型配置
        """
        self.config = config
        self.api_key = config.get('api_key')
        self.api_base = config.get('api_base')
        self.model = config.get('model')
        self.temperature = config.get('temperature', 0.7)
        self.max_tokens = config.get('max_tokens', 2000)
        self.timeout = config.get('timeout', 60)

    @abstractmethod
    def generate(self, prompt: str, **kwargs) -> str:
        """
        生成响应

        Args:
            prompt: 输入提示词
            **kwargs: 其他参数

        Returns:
            生成的文本
        """
        pass

    def _retry_request(self, func, max_retries: int = 3, retry_interval: int = 5):
        """
        重试请求

        Args:
            func: 请求函数
            max_retries: 最大重试次数
            retry_interval: 重试间隔(秒)

        Returns:
            请求结果
        """
        for attempt in range(max_retries):
            try:
                return func()
            except Exception as e:
                if attempt < max_retries - 1:
                    print(f"请求失败，{retry_interval}秒后重试... (尝试 {attempt + 1}/{max_retries})")
                    time.sleep(retry_interval)
                else:
                    raise e


class OpenAIClient(BaseLLMClient):
    """OpenAI API客户端"""

    def generate(self, prompt: str, **kwargs) -> str:
        """生成响应"""
        def _request():
            url = f"{self.api_base}/chat/completions"
            headers = {
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json"
            }

            data = {
                "model": self.model,
                "messages": [
                    {"role": "user", "content": prompt}
                ],
                "temperature": kwargs.get('temperature', self.temperature),
                "max_tokens": kwargs.get('max_tokens', self.max_tokens)
            }

            response = requests.post(
                url,
                headers=headers,
                json=data,
                timeout=self.timeout
            )
            response.raise_for_status()

            result = response.json()
            return result['choices'][0]['message']['content']

        return self._retry_request(_request)


class AnthropicClient(BaseLLMClient):
    """Anthropic API客户端"""

    def generate(self, prompt: str, **kwargs) -> str:
        """生成响应"""
        def _request():
            url = f"{self.api_base}/v1/messages"
            headers = {
                "x-api-key": self.api_key,
                "anthropic-version": "2023-06-01",
                "Content-Type": "application/json"
            }

            data = {
                "model": self.model,
                "messages": [
                    {"role": "user", "content": prompt}
                ],
                "temperature": kwargs.get('temperature', self.temperature),
                "max_tokens": kwargs.get('max_tokens', self.max_tokens)
            }

            response = requests.post(
                url,
                headers=headers,
                json=data,
                timeout=self.timeout
            )
            response.raise_for_status()

            result = response.json()
            return result['content'][0]['text']

        return self._retry_request(_request)


class AzureOpenAIClient(BaseLLMClient):
    """Azure OpenAI API客户端"""

    def generate(self, prompt: str, **kwargs) -> str:
        """生成响应"""
        def _request():
            # Azure OpenAI 使用不同的URL结构
            deployment_name = self.config.get('deployment_name', self.model)
            url = f"{self.api_base}/openai/deployments/{deployment_name}/chat/completions?api-version=2024-02-15-preview"

            headers = {
                "api-key": self.api_key,
                "Content-Type": "application/json"
            }

            data = {
                "messages": [
                    {"role": "user", "content": prompt}
                ],
                "temperature": kwargs.get('temperature', self.temperature),
                "max_tokens": kwargs.get('max_tokens', self.max_tokens)
            }

            response = requests.post(
                url,
                headers=headers,
                json=data,
                timeout=self.timeout
            )
            response.raise_for_status()

            result = response.json()
            return result['choices'][0]['message']['content']

        return self._retry_request(_request)


class CustomClient(BaseLLMClient):
    """自定义API客户端 - 兼容OpenAI格式"""

    def generate(self, prompt: str, **kwargs) -> str:
        """生成响应"""
        def _request():
            url = f"{self.api_base}/chat/completions"
            headers = {
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json"
            }

            data = {
                "model": self.model,
                "messages": [
                    {"role": "user", "content": prompt}
                ],
                "temperature": kwargs.get('temperature', self.temperature),
                "max_tokens": kwargs.get('max_tokens', self.max_tokens)
            }

            response = requests.post(
                url,
                headers=headers,
                json=data,
                timeout=self.timeout
            )
            response.raise_for_status()

            result = response.json()
            # 尝试兼容不同的响应格式
            if 'choices' in result:
                return result['choices'][0]['message']['content']
            elif 'response' in result:
                return result['response']
            else:
                return str(result)

        return self._retry_request(_request)


def create_llm_client(config: Dict[str, Any]) -> BaseLLMClient:
    """
    创建LLM客户端工厂函数

    Args:
        config: 模型配置

    Returns:
        LLM客户端实例
    """
    api_type = config.get('api_type', 'openai').lower()

    client_map = {
        'openai': OpenAIClient,
        'anthropic': AnthropicClient,
        'azure': AzureOpenAIClient,
        'custom': CustomClient
    }

    client_class = client_map.get(api_type)
    if client_class is None:
        raise ValueError(f"不支持的API类型: {api_type}")

    return client_class(config)
