"""
模型管理器
统一管理Gemini和OpenRouter模型的访问
"""

import os
from typing import Dict, Any, Optional, List
from enum import Enum

import os
import sys

# 添加项目根目录到Python路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from integrations.gemini_client import GeminiClient
from integrations.openrouter_client import OpenRouterClient
from models.task import TaskResult

class ModelProvider(Enum):
    """模型提供商枚举"""
    GEMINI = "gemini"
    OPENROUTER = "openrouter"

class ModelManager:
    """模型管理器"""

    def __init__(self):
        """初始化模型管理器"""
        self.clients = {}
        self.default_provider = ModelProvider.GEMINI
        self._initialize_clients()

    def _initialize_clients(self):
        """初始化所有客户端"""
        try:
            # 初始化Gemini客户端
            if os.getenv("GEMINI_API_KEY"):
                self.clients[ModelProvider.GEMINI] = GeminiClient()
                print("✅ Gemini客户端初始化成功")
            else:
                print("⚠️  GEMINI_API_KEY未设置，跳过Gemini客户端初始化")

        except Exception as e:
            print(f"❌ Gemini客户端初始化失败: {e}")

        try:
            # 初始化OpenRouter客户端
            if os.getenv("OPENROUTER_API_KEY"):
                self.clients[ModelProvider.OPENROUTER] = OpenRouterClient()
                print("✅ OpenRouter客户端初始化成功")
            else:
                print("⚠️  OPENROUTER_API_KEY未设置，跳过OpenRouter客户端初始化")

        except Exception as e:
            print(f"❌ OpenRouter客户端初始化失败: {e}")

        # 如果没有客户端初始化成功，使用模拟客户端
        if not self.clients:
            print("⚠️  没有客户端初始化成功，使用模拟模式")
            self.mock_mode = True
        else:
            self.mock_mode = False

    async def generate_text(self,
                           prompt: str,
                           provider: Optional[ModelProvider] = None,
                           model: Optional[str] = None,
                           system_prompt: Optional[str] = None,
                           temperature: float = 0.1,
                           max_tokens: int = 4096) -> TaskResult:
        """
        生成文本

        Args:
            prompt: 用户提示
            provider: 模型提供商
            model: 具体模型名称
            system_prompt: 系统提示
            temperature: 温度参数
            max_tokens: 最大token数

        Returns:
            任务结果
        """
        if self.mock_mode:
            return self._mock_generate_text(prompt, system_prompt)

        # 选择提供商
        selected_provider = provider or self.default_provider

        # 获取客户端
        client = self.clients.get(selected_provider)
        if not client:
            return TaskResult(
                task_id="",
                success=False,
                data=None,
                metadata={"error": f"Provider {selected_provider.value} not available"},
                execution_time=0.0
            )

        # 调用生成方法
        if selected_provider == ModelProvider.GEMINI:
            return await client.generate_text(
                prompt=prompt,
                system_prompt=system_prompt,
                temperature=temperature,
                max_tokens=max_tokens
            )
        elif selected_provider == ModelProvider.OPENROUTER:
            return await client.generate_text(
                prompt=prompt,
                system_prompt=system_prompt,
                model=model,
                temperature=temperature,
                max_tokens=max_tokens
            )
        else:
            return TaskResult(
                task_id="",
                success=False,
                data=None,
                metadata={"error": f"Unsupported provider: {selected_provider.value}"},
                execution_time=0.0
            )

    async def generate_with_fallback(self,
                                    prompt: str,
                                    providers: List[ModelProvider] = None,
                                    models: List[str] = None,
                                    system_prompt: Optional[str] = None,
                                    temperature: float = 0.1) -> TaskResult:
        """
        带回退的文本生成

        Args:
            prompt: 用户提示
            providers: 提供商列表（按优先级）
            models: 模型列表
            system_prompt: 系统提示
            temperature: 温度参数

        Returns:
            任务结果
        """
        if self.mock_mode:
            return self._mock_generate_text(prompt, system_prompt)

        if not providers:
            providers = [ModelProvider.GEMINI, ModelProvider.OPENROUTER]

        last_error = None

        for provider in providers:
            client = self.clients.get(provider)
            if not client:
                continue

            try:
                if provider == ModelProvider.GEMINI:
                    result = await client.generate_text(
                        prompt=prompt,
                        system_prompt=system_prompt,
                        temperature=temperature
                    )
                elif provider == ModelProvider.OPENROUTER:
                    result = await client.generate_with_fallback(
                        prompt=prompt,
                        system_prompt=system_prompt,
                        models=models,
                        temperature=temperature
                    )

                if result.success:
                    return result

                last_error = result.metadata.get("error", "Unknown error")

            except Exception as e:
                last_error = str(e)
                continue

        # 所有提供商都失败了
        return TaskResult(
            task_id="",
            success=False,
            data=None,
            metadata={"error": f"All providers failed. Last error: {last_error}"},
            execution_time=0.0
        )

    async def analyze_content(self,
                             content: str,
                             analysis_type: str,
                             provider: Optional[ModelProvider] = None,
                             model: Optional[str] = None,
                             context: Optional[Dict[str, Any]] = None) -> TaskResult:
        """
        内容分析

        Args:
            content: 要分析的内容
            analysis_type: 分析类型
            provider: 模型提供商
            model: 具体模型名称
            context: 上下文信息

        Returns:
            分析结果
        """
        if self.mock_mode:
            return self._mock_analyze_content(content, analysis_type)

        selected_provider = provider or self.default_provider
        client = self.clients.get(selected_provider)

        if not client:
            return TaskResult(
                task_id="",
                success=False,
                data=None,
                metadata={"error": f"Provider {selected_provider.value} not available"},
                execution_time=0.0
            )

        if selected_provider == ModelProvider.OPENROUTER:
            return await client.analyze_content(
                content=content,
                analysis_type=analysis_type,
                context=context,
                model=model
            )
        else:
            # 不向Gemini客户端传递model参数，避免意外关键字错误
            return await client.analyze_content(
                content=content,
                analysis_type=analysis_type,
                context=context
            )

    async def get_available_models(self) -> Dict[str, List[Dict[str, Any]]]:
        """
        获取所有可用模型

        Returns:
            按提供商分组的模型列表
        """
        models = {}

        for provider, client in self.clients.items():
            try:
                if provider == ModelProvider.OPENROUTER:
                    models[provider.value] = await client.list_available_models()
                else:
                    # Gemini只有一个模型
                    model_info = await client.get_model_info()
                    models[provider.value] = [model_info]
            except Exception as e:
                print(f"Failed to get models for {provider.value}: {e}")
                models[provider.value] = []

        return models

    def get_available_providers(self) -> List[ModelProvider]:
        """获取可用提供商列表"""
        return list(self.clients.keys())

    def set_default_provider(self, provider: ModelProvider):
        """设置默认提供商"""
        if provider in self.clients:
            self.default_provider = provider
        else:
            raise ValueError(f"Provider {provider.value} is not available")

    def _mock_generate_text(self, prompt: str, system_prompt: Optional[str] = None) -> TaskResult:
        """模拟文本生成（用于测试）"""
        mock_response = f"[MOCK] Generated response for: {prompt[:50]}..."

        return TaskResult(
            task_id="",
            success=True,
            data=mock_response,
            metadata={
                "model": "mock-model",
                "provider": "mock",
                "mock": True
            },
            execution_time=0.1,
            tokens_used=50
        )

    def _mock_analyze_content(self, content: str, analysis_type: str) -> TaskResult:
        """模拟内容分析（用于测试）"""
        mock_analysis = f"[MOCK] {analysis_type.upper()} analysis for content: {content[:50]}..."

        return TaskResult(
            task_id="",
            success=True,
            data=mock_analysis,
            metadata={
                "model": "mock-model",
                "provider": "mock",
                "analysis_type": analysis_type,
                "mock": True
            },
            execution_time=0.1,
            tokens_used=30
        )

    async def close(self):
        """关闭所有客户端"""
        for client in self.clients.values():
            if hasattr(client, 'close'):
                try:
                    await client.close()
                except:
                    pass
