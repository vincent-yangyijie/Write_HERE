"""
OpenRouter 客户端
集成OpenRouter平台，支持多种模型
"""

import os
import asyncio
from typing import List, Dict, Any, Optional, AsyncGenerator
import httpx
from openai import AsyncOpenAI

from models.task import TaskResult

class OpenRouterClient:
    """OpenRouter客户端"""

    def __init__(self,
                 api_key: Optional[str] = None,
                 base_url: str = "https://openrouter.ai/api/v1",
                 default_model: str = "anthropic/claude-3-haiku"):
        """初始化OpenRouter客户端"""
        self.api_key = api_key or os.getenv("OPENROUTER_API_KEY")
        if not self.api_key:
            raise ValueError("OPENROUTER_API_KEY environment variable is required")

        self.base_url = base_url
        self.default_model = default_model

        # 初始化OpenAI客户端
        self.client = AsyncOpenAI(
            api_key=self.api_key,
            base_url=self.base_url
        )

    async def generate_text(self,
                           prompt: str,
                           system_prompt: Optional[str] = None,
                           model: Optional[str] = None,
                           temperature: float = 0.1,
                           max_tokens: int = 4096) -> TaskResult:
        """
        生成文本

        Args:
            prompt: 用户提示
            system_prompt: 系统提示
            model: 模型名称
            temperature: 温度参数
            max_tokens: 最大token数

        Returns:
            任务结果
        """
        try:
            # 设置模型
            current_model = model or self.default_model

            # 构建消息
            messages = []
            if system_prompt:
                messages.append({"role": "system", "content": system_prompt})
            messages.append({"role": "user", "content": prompt})

            # 生成响应
            start_time = asyncio.get_event_loop().time()
            response = await self.client.chat.completions.create(
                model=current_model,
                messages=messages,
                temperature=temperature,
                max_tokens=max_tokens
            )
            execution_time = asyncio.get_event_loop().time() - start_time

            content = response.choices[0].message.content

            return TaskResult(
                task_id="",  # 由调用方设置
                success=True,
                data=content,
                metadata={
                    "model": current_model,
                    "provider": "OpenRouter",
                    "temperature": temperature,
                    "max_tokens": max_tokens
                },
                execution_time=execution_time,
                tokens_used=self._estimate_tokens(prompt, content)
            )

        except Exception as e:
            return TaskResult(
                task_id="",
                success=False,
                data=None,
                metadata={"error": str(e)},
                execution_time=0.0
            )

    async def generate_stream(self,
                             prompt: str,
                             system_prompt: Optional[str] = None,
                             model: Optional[str] = None,
                             temperature: float = 0.1) -> AsyncGenerator[str, None]:
        """
        流式生成文本

        Args:
            prompt: 用户提示
            system_prompt: 系统提示
            model: 模型名称
            temperature: 温度参数

        Yields:
            生成的文本片段
        """
        try:
            # 设置模型
            current_model = model or self.default_model

            # 构建消息
            messages = []
            if system_prompt:
                messages.append(SystemMessage(content=system_prompt))
            messages.append(HumanMessage(content=prompt))

            # 临时设置参数
            original_model = self.llm.model_name
            original_temp = self.llm.temperature

            self.llm.model_name = current_model
            self.llm.temperature = temperature

            # 流式生成
            async for chunk in self.llm.astream(messages):
                if chunk.content:
                    yield chunk.content

            # 恢复原始设置
            self.llm.model_name = original_model
            self.llm.temperature = original_temp

        except Exception as e:
            yield f"Error: {str(e)}"

    async def list_available_models(self) -> List[Dict[str, Any]]:
        """
        获取可用模型列表

        Returns:
            模型列表
        """
        try:
            response = await self.client.get(f"{self.base_url}/models")
            response.raise_for_status()
            data = response.json()

            models = []
            for model in data.get("data", []):
                models.append({
                    "id": model["id"],
                    "name": model.get("name", model["id"]),
                    "description": model.get("description", ""),
                    "context_length": model.get("context_length", 4096),
                    "pricing": model.get("pricing", {}),
                    "supported_features": ["text_generation"]
                })

            return models

        except Exception as e:
            print(f"Failed to fetch models: {e}")
            return []

    async def generate_with_fallback(self,
                                    prompt: str,
                                    system_prompt: Optional[str] = None,
                                    models: List[str] = None,
                                    temperature: float = 0.1) -> TaskResult:
        """
        带回退的文本生成

        Args:
            prompt: 用户提示
            system_prompt: 系统提示
            models: 模型列表（按优先级排序）
            temperature: 温度参数

        Returns:
            任务结果
        """
        if not models:
            models = [self.default_model]

        last_error = None

        for model in models:
            try:
                result = await self.generate_text(
                    prompt=prompt,
                    system_prompt=system_prompt,
                    model=model,
                    temperature=temperature
                )

                if result.success:
                    return result

                last_error = result.metadata.get("error", "Unknown error")

            except Exception as e:
                last_error = str(e)
                continue

        # 所有模型都失败了
        return TaskResult(
            task_id="",
            success=False,
            data=None,
            metadata={"error": f"All models failed. Last error: {last_error}"},
            execution_time=0.0
        )

    async def analyze_content(self,
                             content: str,
                             analysis_type: str,
                             model: Optional[str] = None,
                             context: Optional[Dict[str, Any]] = None) -> TaskResult:
        """
        内容分析

        Args:
            content: 要分析的内容
            analysis_type: 分析类型
            model: 使用的模型
            context: 上下文信息

        Returns:
            分析结果
        """
        try:
            # 构建分析提示
            system_prompt = self._build_analysis_system_prompt(analysis_type)
            user_prompt = self._build_analysis_user_prompt(content, context)

            return await self.generate_text(
                prompt=user_prompt,
                system_prompt=system_prompt,
                model=model,
                temperature=0.2
            )

        except Exception as e:
            return TaskResult(
                task_id="",
                success=False,
                data=None,
                metadata={"error": str(e)},
                execution_time=0.0
            )

    async def get_model_info(self, model: Optional[str] = None) -> Dict[str, Any]:
        """获取模型信息"""
        current_model = model or self.default_model

        return {
            "model_name": current_model,
            "provider": "OpenRouter",
            "capabilities": ["text_generation", "multiple_models", "streaming", "fallback"],
            "max_tokens": 4096,
            "supports_vision": False
        }

    def _build_analysis_system_prompt(self, analysis_type: str) -> str:
        """构建分析系统提示"""
        prompts = {
            "sentiment": "你是一个情感分析专家，请分析文本的情感倾向。",
            "summary": "你是一个文本摘要专家，请提供准确、简洁的摘要。",
            "keywords": "你是一个关键词提取专家，请提取文本中的关键概念和术语。",
            "structure": "你是一个结构分析专家，请分析文本的逻辑结构和组织方式。",
            "quality": "你是一个质量评估专家，请评估文本的学术质量和写作水平。",
            "creativity": "你是一个创意写作专家，请从创意角度分析文本。",
            "logic": "你是一个逻辑分析专家，请分析文本的逻辑性和推理过程。"
        }
        return prompts.get(analysis_type, "你是一个专业的内容分析助手。")

    def _build_analysis_user_prompt(self, content: str, context: Optional[Dict[str, Any]]) -> str:
        """构建分析用户提示"""
        prompt = f"请分析以下内容：\n\n{content}"

        if context:
            prompt += f"\n\n上下文信息：{context}"

        return prompt

    def _estimate_tokens(self, input_text: str, output_text: str) -> int:
        """估算token使用量"""
        # 简单估算：1个中文字符≈1.5个token，1个英文单词≈1.3个token
        input_tokens = len(input_text) * 1.2  # 保守估算
        output_tokens = len(output_text) * 1.2
        return int(input_tokens + output_tokens)

    async def close(self):
        """关闭客户端"""
        await self.client.aclose()
