"""LLM客户端 - 支持多种云端API"""
from abc import ABC, abstractmethod
from typing import Iterator, Dict, Any, Optional
import os
from loguru import logger

from ..config import LLM_CONFIG


class BaseLLMClient(ABC):
    """LLM客户端抽象基类"""

    @abstractmethod
    def chat(
        self, messages: list, temperature: float = 0.7, max_tokens: int = 2000, **kwargs
    ) -> str:
        """同步对话"""
        pass

    @abstractmethod
    def chat_stream(
        self, messages: list, temperature: float = 0.7, max_tokens: int = 2000, **kwargs
    ) -> Iterator[str]:
        """流式对话"""
        pass


class OpenAIClient(BaseLLMClient):
    """OpenAI API客户端"""

    def __init__(self, api_key: str = None, base_url: str = None, model: str = None):
        try:
            from openai import OpenAI
        except ImportError:
            raise ImportError("请安装openai: pip install openai")

        self.api_key = api_key or os.getenv("OPENAI_API_KEY")
        self.base_url = base_url or os.getenv("OPENAI_BASE_URL")
        self.model = model or LLM_CONFIG.get("model", "gpt-4")

        client_kwargs = {"api_key": self.api_key}
        if self.base_url:
            client_kwargs["base_url"] = self.base_url

        self.client = OpenAI(**client_kwargs)
        logger.info(f"OpenAI客户端初始化完成，模型: {self.model}")

    def chat(
        self, messages: list, temperature: float = 0.7, max_tokens: int = 2000, **kwargs
    ) -> str:
        """同步对话"""
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                temperature=temperature,
                max_tokens=max_tokens,
                **kwargs,
            )
            return response.choices[0].message.content
        except Exception as e:
            logger.error(f"OpenAI API调用失败: {e}")
            raise

    def chat_stream(
        self, messages: list, temperature: float = 0.7, max_tokens: int = 2000, **kwargs
    ) -> Iterator[str]:
        """流式对话"""
        try:
            stream = self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                temperature=temperature,
                max_tokens=max_tokens,
                stream=True,
                **kwargs,
            )
            for chunk in stream:
                if chunk.choices[0].delta.content:
                    yield chunk.choices[0].delta.content
        except Exception as e:
            logger.error(f"OpenAI流式API调用失败: {e}")
            raise


class AnthropicClient(BaseLLMClient):
    """Anthropic Claude API客户端"""

    def __init__(self, api_key: str = None, model: str = None):
        try:
            from anthropic import Anthropic
        except ImportError:
            raise ImportError("请安装anthropic: pip install anthropic")

        self.api_key = api_key or os.getenv("ANTHROPIC_API_KEY")
        self.model = model or "claude-3-sonnet-20240229"

        self.client = Anthropic(api_key=self.api_key)
        logger.info(f"Anthropic客户端初始化完成，模型: {self.model}")

    def _convert_messages(self, messages: list) -> tuple:
        """转换为Anthropic格式"""
        system = ""
        converted_messages = []

        for msg in messages:
            if msg["role"] == "system":
                system = msg["content"]
            elif msg["role"] == "user":
                converted_messages.append({
                    "role": "user",
                    "content": msg["content"]
                })
            elif msg["role"] == "assistant":
                converted_messages.append({
                    "role": "assistant",
                    "content": msg["content"]
                })

        return system, converted_messages

    def chat(
        self, messages: list, temperature: float = 0.7, max_tokens: int = 2000, **kwargs
    ) -> str:
        """同步对话"""
        try:
            system, converted_messages = self._convert_messages(messages)

            response = self.client.messages.create(
                model=self.model,
                max_tokens=max_tokens,
                temperature=temperature,
                system=system,
                messages=converted_messages,
            )
            return response.content[0].text
        except Exception as e:
            logger.error(f"Anthropic API调用失败: {e}")
            raise

    def chat_stream(
        self, messages: list, temperature: float = 0.7, max_tokens: int = 2000, **kwargs
    ) -> Iterator[str]:
        """流式对话"""
        try:
            system, converted_messages = self._convert_messages(messages)

            with self.client.messages.stream(
                model=self.model,
                max_tokens=max_tokens,
                temperature=temperature,
                system=system,
                messages=converted_messages,
            ) as stream:
                for text in stream.text_stream:
                    yield text
        except Exception as e:
            logger.error(f"Anthropic流式API调用失败: {e}")
            raise


class DashScopeClient(BaseLLMClient):
    """阿里云DashScope API客户端 (通义千问)"""

    def __init__(self, api_key: str = None, model: str = None):
        self.api_key = api_key or os.getenv("DASHSCOPE_API_KEY")
        self.model = model or "qwen-max"
        self.base_url = "https://dashscope.aliyuncs.com/api/v1"

        logger.info(f"DashScope客户端初始化完成，模型: {self.model}")

    def _make_request(self, messages: list, stream: bool = False, **kwargs):
        """发送API请求"""
        import requests

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }

        data = {
            "model": self.model,
            "input": {"messages": messages},
            "parameters": {
                "temperature": kwargs.get("temperature", 0.7),
                "max_tokens": kwargs.get("max_tokens", 2000),
                "result_format": "message",
            },
        }

        url = f"{self.base_url}/services/aigc/text-generation/generation"

        if stream:
            data["parameters"]["incremental_output"] = True

        response = requests.post(
            url, headers=headers, json=data, stream=stream, timeout=120
        )
        response.raise_for_status()

        return response

    def chat(
        self, messages: list, temperature: float = 0.7, max_tokens: int = 2000, **kwargs
    ) -> str:
        """同步对话"""
        try:
            response = self._make_request(
                messages, stream=False, temperature=temperature, max_tokens=max_tokens
            )
            result = response.json()

            if "output" in result and "choices" in result["output"]:
                return result["output"]["choices"][0]["message"]["content"]
            else:
                raise ValueError(f"Unexpected response format: {result}")

        except Exception as e:
            logger.error(f"DashScope API调用失败: {e}")
            raise

    def chat_stream(
        self, messages: list, temperature: float = 0.7, max_tokens: int = 2000, **kwargs
    ):
        """流式对话"""
        try:
            response = self._make_request(
                messages, stream=True, temperature=temperature, max_tokens=max_tokens
            )

            for line in response.iter_lines():
                if line:
                    line = line.decode("utf-8")
                    if line.startswith("data:"):
                        data_str = line[5:].strip()
                        if data_str:
                            import json

                            try:
                                data = json.loads(data_str)
                                if "output" in data and "choices" in data["output"]:
                                    content = data["output"]["choices"][0]["message"].get(
                                        "content", ""
                                    )
                                    if content:
                                        yield content
                            except json.JSONDecodeError:
                                pass

        except Exception as e:
            logger.error(f"DashScope流式API调用失败: {e}")
            raise


class LLMClientFactory:
    """LLM客户端工厂"""

    _clients = {}

    @classmethod
    def get_client(cls, provider: str = None) -> BaseLLMClient:
        """获取LLM客户端"""
        provider = provider or LLM_CONFIG.get("provider", "openai")

        if provider not in cls._clients:
            if provider == "openai":
                cls._clients[provider] = OpenAIClient()
            elif provider == "anthropic":
                cls._clients[provider] = AnthropicClient()
            elif provider == "dashscope":
                cls._clients[provider] = DashScopeClient()
            else:
                raise ValueError(f"不支持的LLM提供商: {provider}")

        return cls._clients[provider]

    @classmethod
    def clear_cache(cls):
        """清除客户端缓存"""
        cls._clients.clear()


def get_llm_client(provider: str = None) -> BaseLLMClient:
    """获取LLM客户端的便捷函数"""
    return LLMClientFactory.get_client(provider)
