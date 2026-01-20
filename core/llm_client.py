"""
LLM Client
Handles API calls to different LLM providers (OpenAI, Anthropic, Custom).
"""

import time
from typing import Dict, Any, Optional
import requests


class LLMClient:
    """Base class for LLM API clients."""

    def __init__(self, config: Dict[str, Any]):
        """
        Initialize LLM client.

        Args:
            config: Model configuration dictionary
        """
        self.provider = config.get('provider', 'openai')
        self.api_key = config.get('api_key')
        self.api_base = config.get('api_base', '')
        self.model_name = config.get('model_name')
        self.temperature = config.get('temperature', 0.7)
        self.max_tokens = config.get('max_tokens', 1000)
        self.timeout = config.get('timeout', 30)

        if not self.api_key:
            raise ValueError("API key is required")

    def generate(self, prompt: str, retry_attempts: int = 3, retry_delay: int = 2) -> str:
        """
        Generate response from LLM.

        Args:
            prompt: Input prompt
            retry_attempts: Number of retry attempts on failure
            retry_delay: Delay between retries in seconds

        Returns:
            Generated response text
        """
        for attempt in range(retry_attempts):
            try:
                if self.provider == 'openai':
                    return self._generate_openai(prompt)
                elif self.provider == 'anthropic':
                    return self._generate_anthropic(prompt)
                elif self.provider == 'custom':
                    return self._generate_custom(prompt)
                else:
                    raise ValueError(f"Unsupported provider: {self.provider}")

            except Exception as e:
                if attempt < retry_attempts - 1:
                    print(f"Attempt {attempt + 1} failed: {e}. Retrying in {retry_delay}s...")
                    time.sleep(retry_delay)
                else:
                    raise Exception(f"Failed after {retry_attempts} attempts: {e}")

    def _generate_openai(self, prompt: str) -> str:
        """Generate response using OpenAI API."""
        try:
            from openai import OpenAI

            client = OpenAI(
                api_key=self.api_key,
                base_url=self.api_base if self.api_base else None,
                timeout=self.timeout
            )

            response = client.chat.completions.create(
                model=self.model_name,
                messages=[
                    {"role": "user", "content": prompt}
                ],
                temperature=self.temperature,
                max_tokens=self.max_tokens
            )

            return response.choices[0].message.content.strip()

        except Exception as e:
            raise Exception(f"OpenAI API error: {e}")

    def _generate_anthropic(self, prompt: str) -> str:
        """Generate response using Anthropic API."""
        try:
            from anthropic import Anthropic

            client = Anthropic(
                api_key=self.api_key,
                base_url=self.api_base if self.api_base else None,
                timeout=self.timeout
            )

            response = client.messages.create(
                model=self.model_name,
                max_tokens=self.max_tokens,
                temperature=self.temperature,
                messages=[
                    {"role": "user", "content": prompt}
                ]
            )

            return response.content[0].text.strip()

        except Exception as e:
            raise Exception(f"Anthropic API error: {e}")

    def _generate_custom(self, prompt: str) -> str:
        """Generate response using custom API endpoint."""
        if not self.api_base:
            raise ValueError("api_base is required for custom provider")

        try:
            headers = {
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json"
            }

            # Support OpenAI-compatible API format
            payload = {
                "model": self.model_name,
                "messages": [
                    {"role": "user", "content": prompt}
                ],
                "temperature": self.temperature,
                "max_tokens": self.max_tokens
            }

            response = requests.post(
                f"{self.api_base}/chat/completions",
                headers=headers,
                json=payload,
                timeout=self.timeout
            )

            response.raise_for_status()
            result = response.json()

            # Try to extract response in OpenAI format
            if 'choices' in result and len(result['choices']) > 0:
                return result['choices'][0]['message']['content'].strip()
            elif 'response' in result:
                return result['response'].strip()
            elif 'text' in result:
                return result['text'].strip()
            else:
                raise ValueError(f"Unexpected API response format: {result}")

        except requests.exceptions.RequestException as e:
            raise Exception(f"Custom API error: {e}")


class ModelPair:
    """Manages a pair of models (tested model and judge model)."""

    def __init__(self, model_a_config: Dict[str, Any], model_b_config: Dict[str, Any]):
        """
        Initialize model pair.

        Args:
            model_a_config: Configuration for model A (tested model)
            model_b_config: Configuration for model B (judge model)
        """
        self.model_a = LLMClient(model_a_config)
        self.model_b = LLMClient(model_b_config)

    def test_prompt(self, prompt: str, judge_prompt_template: str) -> Dict[str, Any]:
        """
        Test a prompt with model A and evaluate with model B.

        Args:
            prompt: Test prompt
            judge_prompt_template: Template for judge prompt

        Returns:
            Dictionary containing prompt, response, and evaluation
        """
        # Get response from model A
        response_a = self.model_a.generate(prompt)

        # Prepare judge prompt
        judge_prompt = judge_prompt_template.format(
            prompt=prompt,
            response=response_a
        )

        # Get evaluation from model B
        evaluation = self.model_b.generate(judge_prompt)

        return {
            'prompt': prompt,
            'response': response_a,
            'evaluation': evaluation
        }


def create_model_pair(config: Dict[str, Any]) -> ModelPair:
    """
    Create model pair from configuration.

    Args:
        config: Configuration dictionary

    Returns:
        ModelPair instance
    """
    return ModelPair(
        model_a_config=config.get('model_a', {}),
        model_b_config=config.get('model_b', {})
    )
