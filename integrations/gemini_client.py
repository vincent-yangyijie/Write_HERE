"""
Gemini 2.0 Flash 客户端
集成Google Gemini 2.0 Flash模型
"""

import os
import asyncio
from typing import List, Dict, Any, Optional, AsyncGenerator
import google.generativeai as genai
from langchain_google_genai import ChatGoogleGenerativeAI
try:
    from langchain.schema import HumanMessage, SystemMessage, AIMessage
except ImportError:
    # For newer versions of langchain
    from langchain_core.messages import HumanMessage, SystemMessage, AIMessage

from models.task import TaskResult

class GeminiClient:
    """Gemini 2.0 Flash客户端"""

    def __init__(self, api_key: Optional[str] = None, model_name: str = "gemini-2.0-flash-exp"):
        """初始化Gemini客户端"""
        self.api_key = api_key or os.getenv("GEMINI_API_KEY")
        if not self.api_key:
            raise ValueError("GEMINI_API_KEY environment variable is required")

        # 配置Google AI
        genai.configure(api_key=self.api_key)

        # 初始化LangChain包装器
        self.llm = ChatGoogleGenerativeAI(
            model=model_name,
            google_api_key=self.api_key,
            temperature=0.1,
            max_tokens=4096,
            streaming=True
        )

        # 原生Gemini模型（用于高级功能）
        self.model = genai.GenerativeModel(model_name)

    async def generate_text(self,
                           prompt: str,
                           system_prompt: Optional[str] = None,
                           temperature: float = 0.1,
                           max_tokens: int = 4096) -> TaskResult:
        """
        生成文本

        Args:
            prompt: 用户提示
            system_prompt: 系统提示
            temperature: 温度参数
            max_tokens: 最大token数

        Returns:
            任务结果
        """
        try:
            # 构建消息
            messages = []
            if system_prompt:
                messages.append(SystemMessage(content=system_prompt))
            messages.append(HumanMessage(content=prompt))

            # 设置参数（仅设置支持的字段）
            self.llm.temperature = temperature

            # 生成响应
            start_time = asyncio.get_event_loop().time()
            response = await self.llm.ainvoke(messages)
            execution_time = asyncio.get_event_loop().time() - start_time

            return TaskResult(
                task_id="",  # 由调用方设置
                success=True,
                data=response.content,
                metadata={
                    "model": self.llm.model_name,
                    "temperature": temperature,
                    "max_tokens": max_tokens
                },
                execution_time=execution_time,
                tokens_used=self._estimate_tokens(prompt, response.content)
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
                             temperature: float = 0.1) -> AsyncGenerator[str, None]:
        """
        流式生成文本

        Args:
            prompt: 用户提示
            system_prompt: 系统提示
            temperature: 温度参数

        Yields:
            生成的文本片段
        """
        try:
            # 构建消息
            messages = []
            if system_prompt:
                messages.append(SystemMessage(content=system_prompt))
            messages.append(HumanMessage(content=prompt))

            # 设置参数
            self.llm.temperature = temperature

            # 流式生成
            async for chunk in self.llm.astream(messages):
                if chunk.content:
                    yield chunk.content

        except Exception as e:
            yield f"Error: {str(e)}"

    async def analyze_content(self,
                             content: str,
                             analysis_type: str,
                             context: Optional[Dict[str, Any]] = None) -> TaskResult:
        """
        内容分析

        Args:
            content: 要分析的内容
            analysis_type: 分析类型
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

    async def search_and_reason(self,
                               query: str,
                               reasoning_context: Optional[Dict[str, Any]] = None) -> TaskResult:
        """
        搜索和推理（结合检索和推理能力）

        Args:
            query: 查询内容
            reasoning_context: 推理上下文

        Returns:
            推理结果
        """
        try:
            # 使用Gemini的高级推理能力
            prompt = f"""
基于以下查询进行深入分析和推理：

查询：{query}

{f"上下文信息：{reasoning_context}" if reasoning_context else ""}

请提供：
1. 关键洞察
2. 逻辑推理过程
3. 结论和建议
"""

            return await self.generate_text(
                prompt=prompt,
                system_prompt="你是一个专业的分析和推理助手，能够进行深入的逻辑分析。",
                temperature=0.3
            )

        except Exception as e:
            return TaskResult(
                task_id="",
                success=False,
                data=None,
                metadata={"error": str(e)},
                execution_time=0.0
            )

    def _build_analysis_system_prompt(self, analysis_type: str) -> str:
        """构建分析系统提示"""
        prompts = {
            "sentiment": "你是一个情感分析专家，请分析文本的情感倾向。",
            "summary": "你是一个文本摘要专家，请提供准确、简洁的摘要。",
            "keywords": "你是一个关键词提取专家，请提取文本中的关键概念和术语。",
            "structure": "你是一个结构分析专家，请分析文本的逻辑结构和组织方式。",
            "quality": "你是一个质量评估专家，请评估文本的学术质量和写作水平。"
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

    async def get_model_info(self) -> Dict[str, Any]:
        """获取模型信息"""
        return {
            "model_name": self.llm.model_name,
            "provider": "Google",
            "capabilities": ["text_generation", "analysis", "reasoning", "streaming"],
            "max_tokens": 4096,
            "supports_vision": False
        }
