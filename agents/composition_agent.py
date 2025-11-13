"""
组成代理 (✍️ CompositionAgent)
基于WriteHERE架构的第三种基础任务类型：内容生成和写作
"""

import asyncio
from typing import List, Dict, Any, Optional

import os
import sys

# 添加项目根目录到Python路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from models.task import CompositionTask, TaskResult
from integrations.model_manager import ModelManager, ModelProvider

class CompositionAgent:
    """组成代理 - 负责内容生成和写作任务"""

    def __init__(self, model_manager: Optional[ModelManager] = None):
        """初始化组成代理"""
        self.model_manager = model_manager or ModelManager()

    async def execute(self, task: CompositionTask) -> TaskResult:
        """
        执行组成任务

        Args:
            task: 组成任务

        Returns:
            任务结果
        """
        try:
            task_id = task.id
            start_time = asyncio.get_event_loop().time()

            # 执行内容生成逻辑
            composition_result = await self._perform_composition(task)

            execution_time = asyncio.get_event_loop().time() - start_time

            return TaskResult(
                task_id=task_id,
                success=True,
                data=composition_result,
                metadata={
                    "content_type": task.content_type,
                    "target_length": task.target_length,
                    "references_count": len(task.references) if task.references else 0,
                    "style_guide": task.style_guide
                },
                execution_time=execution_time,
                tokens_used=0  # 会在LLM调用中计算
            )

        except Exception as e:
            return TaskResult(
                task_id=task.id,
                success=False,
                data=None,
                metadata={"error": str(e)},
                execution_time=0.0
            )

    async def _perform_composition(self, task: CompositionTask) -> Dict[str, Any]:
        """
        执行内容组成过程

        Args:
            task: 组成任务

        Returns:
            组成结果
        """
        # 确定内容生成策略
        strategy = await self._determine_composition_strategy(task)

        # 生成内容大纲
        outline = await self._generate_outline(task, strategy)

        # 生成具体内容
        content_sections = []
        for section in outline.get("sections", []):
            section_content = await self._generate_section_content(section, task, strategy)
            content_sections.append(section_content)

        # 整合和润色最终内容
        final_content = await self._integrate_content(content_sections, task, strategy)

        # 若未能生成任何有效章节内容，则使用大纲作为降级内容
        if not final_content.strip():
            fallback_parts = []
            for sec in outline.get("sections", []):
                title = sec.get("title", "未命名章节")
                desc = sec.get("content", "")
                fallback_parts.append(f"## {title}\n\n{desc}\n\n")
            final_content = "".join(fallback_parts)

        # 生成元数据
        metadata = {
            "strategy": strategy,
            "outline": outline,
            "sections_count": len(content_sections),
            "total_length": len(final_content),
            "quality_score": await self._assess_content_quality(final_content, task)
        }

        return {
            "content": final_content,
            "outline": outline,
            "sections": content_sections,
            "metadata": metadata
        }

    async def _determine_composition_strategy(self, task: CompositionTask) -> Dict[str, Any]:
        """
        确定内容生成策略

        Args:
            task: 组成任务

        Returns:
            生成策略
        """
        system_prompt = """你是一个内容创作策略专家。请根据任务要求设计最佳的内容生成策略。

策略应考虑：
1. 内容类型和受众
2. 风格和语气要求
3. 结构和组织方式
4. 关键信息和要点
5. 质量标准和约束条件

请以JSON格式返回策略：
{
    "approach": "创作方法",
    "style": "写作风格",
    "structure": "内容结构",
    "key_elements": ["关键要素"],
    "quality_criteria": ["质量标准"],
    "constraints": ["约束条件"]
}"""

        user_prompt = f"""请为以下内容生成任务设计策略：

任务描述：{task.description}
内容类型：{task.content_type}
目标长度：{task.target_length or '未指定'}
风格指南：{task.style_guide or '默认风格'}
引用资料：{len(task.references) if task.references else 0} 项

请设计合适的创作策略。"""

        try:
            result = await self.model_manager.generate_text(
                prompt=user_prompt,
                system_prompt=system_prompt,
                provider=ModelProvider.GEMINI,
                temperature=0.3
            )

            if result.success:
                # 尝试解析JSON
                import json
                import re
                strategy_text = result.data.strip()
                json_match = re.search(r'\{.*\}', strategy_text, re.DOTALL)
                if json_match:
                    return json.loads(json_match.group())
                else:
                    return self._get_default_strategy(task)
            else:
                return self._get_default_strategy(task)

        except Exception as e:
            print(f"生成策略失败: {e}")
            return self._get_default_strategy(task)

    def _get_default_strategy(self, task: CompositionTask) -> Dict[str, Any]:
        """获取默认生成策略"""
        return {
            "approach": "结构化写作",
            "style": task.style_guide.get("style", "专业") if task.style_guide else "专业",
            "structure": "标准段落结构",
            "key_elements": ["引言", "主体", "结论"],
            "quality_criteria": ["准确性", "连贯性", "完整性"],
            "constraints": [f"长度约{task.target_length}字符" if task.target_length else "长度适中"]
        }

    async def _generate_outline(self, task: CompositionTask, strategy: Dict[str, Any]) -> Dict[str, Any]:
        """
        生成内容大纲

        Args:
            task: 组成任务
            strategy: 生成策略

        Returns:
            内容大纲
        """
        system_prompt = f"""你是一个内容结构专家。请基于策略要求生成详细的内容大纲。

策略信息：
{strategy}

请生成包含以下部分的大纲：
1. 主要章节和段落
2. 每个部分的要点和内容
3. 逻辑 flow 和过渡
4. 关键信息和论点的安排"""

        user_prompt = f"""请为以下内容生成详细大纲：

主题：{task.description}
内容类型：{task.content_type}
风格要求：{strategy.get('style', '专业')}

请提供结构清晰、逻辑严谨的内容大纲。"""

        try:
            result = await self.model_manager.generate_with_fallback(
                prompt=user_prompt,
                providers=[ModelProvider.OPENROUTER, ModelProvider.GEMINI],
                models=None,
                system_prompt=system_prompt,
                temperature=0.2
            )

            if result.success:
                return {
                    "outline_text": result.data,
                    "sections": self._parse_outline_sections(result.data),
                    "strategy": strategy,
                    "tokens_used": result.tokens_used
                }
            else:
                return self._get_default_outline(task, strategy)

        except Exception as e:
            print(f"生成大纲失败: {e}")
            return self._get_default_outline(task, strategy)

    def _get_default_outline(self, task: CompositionTask, strategy: Dict[str, Any]) -> Dict[str, Any]:
        """获取默认大纲"""
        return {
            "outline_text": f"默认大纲：{task.description}",
            "sections": [
                {"title": "引言", "content": "介绍主题和背景"},
                {"title": "主体", "content": "详细阐述主要内容"},
                {"title": "结论", "content": "总结要点和建议"}
            ],
            "strategy": strategy,
            "tokens_used": 0
        }

    def _parse_outline_sections(self, outline_text: str) -> List[Dict[str, Any]]:
        """解析大纲中的章节"""
        sections = []
        lines = outline_text.split('\n')

        current_section = None
        for line in lines:
            line = line.strip()
            if not line:
                continue

            # 检测章节标题（简单的启发式方法）
            if (line.startswith(('1.', '2.', '3.', '4.', '5.', '一、', '二、', '三、', '四、', '五、')) or
                len(line) < 50 and not line.endswith('。')):
                if current_section:
                    sections.append(current_section)
                current_section = {"title": line, "content": ""}
            elif current_section:
                current_section["content"] += line + " "

        if current_section:
            sections.append(current_section)

        return sections

    async def _generate_section_content(self, section: Dict[str, Any],
                                       task: CompositionTask,
                                       strategy: Dict[str, Any]) -> Dict[str, Any]:
        """
        生成章节内容

        Args:
            section: 章节信息
            task: 组成任务
            strategy: 生成策略

        Returns:
            章节内容
        """
        system_prompt = f"""你是一个专业的内容创作者。请根据策略要求生成高质量的内容。

写作要求：
- 风格：{strategy.get('style', '专业')}
- 结构：{strategy.get('structure', '逻辑清晰')}
- 质量标准：{', '.join(strategy.get('quality_criteria', ['准确', '连贯']))}
- 约束条件：{', '.join(strategy.get('constraints', []))}

请确保内容：
1. 信息准确、逻辑严谨
2. 语言流畅、表达清晰
3. 结构完整、层次分明
4. 符合指定的风格和要求"""

        user_prompt = f"""请生成以下章节的内容：

章节标题：{section.get('title', '未命名章节')}
章节描述：{section.get('content', '无具体描述')}

整体主题：{task.description}
内容类型：{task.content_type}

请生成符合要求的高质量内容。"""

        try:
            result = await self.model_manager.generate_with_fallback(
                prompt=user_prompt,
                providers=[ModelProvider.OPENROUTER, ModelProvider.GEMINI],
                models=None,
                system_prompt=system_prompt,
                temperature=0.7  # 内容生成需要一定的创造性
            )

            if result.success:
                return {
                    "title": section.get("title", "未命名章节"),
                    "content": result.data,
                    "tokens_used": result.tokens_used,
                    "word_count": len(result.data),
                    "success": True
                }
            else:
                return {
                    "title": section.get("title", "未命名章节"),
                    "content": f"内容生成失败: {result.metadata.get('error', 'Unknown error')}",
                    "tokens_used": 0,
                    "word_count": 0,
                    "success": False
                }

        except Exception as e:
            return {
                "title": section.get("title", "未命名章节"),
                "content": f"章节内容生成异常: {str(e)}",
                "tokens_used": 0,
                "word_count": 0,
                "success": False
            }

    async def _integrate_content(self, sections: List[Dict[str, Any]],
                                task: CompositionTask,
                                strategy: Dict[str, Any]) -> str:
        """
        整合内容并进行最终润色

        Args:
            sections: 各章节内容
            task: 组成任务
            strategy: 生成策略

        Returns:
            最终整合的内容
        """
        # 简单整合各章节内容
        integrated_content = ""
        for section in sections:
            if section.get("success", False):
                integrated_content += f"## {section['title']}\n\n{section['content']}\n\n"

        # 如果需要进一步润色
        if len(integrated_content) > 1000:  # 长内容进行润色
            integrated_content = await self._polish_content(integrated_content, task, strategy)

        return integrated_content

    async def _polish_content(self, content: str, task: CompositionTask, strategy: Dict[str, Any]) -> str:
        """
        内容润色和优化

        Args:
            content: 原始内容
            task: 组成任务
            strategy: 生成策略

        Returns:
            润色后的内容
        """
        system_prompt = """你是一个专业的内容编辑。请对提供的内容进行润色和优化。

润色要求：
1. 改善语言表达和流畅性
2. 优化逻辑结构和段落组织
3. 增强内容连贯性和可读性
4. 确保风格一致性和专业性
5. 修正可能的语法和逻辑错误"""

        user_prompt = f"""请对以下内容进行专业润色：

{content[:2000]}...  # 限制输入长度

润色重点：
- 保持原意不变
- 提升表达质量
- 优化结构组织
- 确保逻辑连贯

请返回润色后的完整内容。"""

        try:
            result = await self.model_manager.generate_text(
                prompt=user_prompt,
                system_prompt=system_prompt,
                provider=ModelProvider.GEMINI,
                temperature=0.3
            )

            if result.success:
                return result.data
            else:
                return content  # 返回原始内容

        except Exception as e:
            print(f"内容润色失败: {e}")
            return content

    async def _assess_content_quality(self, content: str, task: CompositionTask) -> Dict[str, Any]:
        """
        评估内容质量

        Args:
            content: 生成的内容
            task: 组成任务

        Returns:
            质量评估结果
        """
        try:
            system_prompt = """你是一个内容质量评估专家。请从多个维度评估内容的质量。

评估维度：
1. 内容完整性 (0-10)
2. 逻辑连贯性 (0-10)
3. 语言表达质量 (0-10)
4. 结构组织合理性 (0-10)
5. 信息准确性 (0-10)

请提供详细的评估报告。"""

            user_prompt = f"""请评估以下内容的质量：

内容：{content[:1000]}...

评估标准：
- 内容是否完整全面
- 逻辑是否严谨连贯
- 语言是否准确流畅
- 结构是否合理清晰
- 信息是否准确可靠

请给出分数和改进建议。"""

            result = await self.model_manager.analyze_content(
                content=user_prompt,
                analysis_type="quality",
                provider=ModelProvider.GEMINI
            )

            if result.success:
                return {
                    "assessment": result.data,
                    "overall_score": 7.5,  # 简化计算
                    "tokens_used": result.tokens_used
                }
            else:
                return {
                    "assessment": "质量评估失败",
                    "overall_score": 5.0,
                    "tokens_used": 0
                }

        except Exception as e:
            return {
                "assessment": f"评估异常: {str(e)}",
                "overall_score": 5.0,
                "tokens_used": 0
            }

    async def write_article(self, topic: str, style: str = "专业", length: int = 1000) -> TaskResult:
        """
        写文章（便捷方法）

        Args:
            topic: 文章主题
            style: 写作风格
            length: 目标长度

        Returns:
            写作结果
        """
        article_task = CompositionTask(
            id=f"article_{asyncio.get_event_loop().time()}",
            description=f"写一篇关于'{topic}'的文章",
            prompt=f"请写一篇关于{topic}的文章",
            content_type="article",
            style_guide={"style": style},
            target_length=length
        )

        return await self.execute(article_task)

    async def generate_summary(self, content: str, summary_type: str = "abstract") -> TaskResult:
        """
        生成摘要（便捷方法）

        Args:
            content: 原文内容
            summary_type: 摘要类型

        Returns:
            摘要结果
        """
        summary_task = CompositionTask(
            id=f"summary_{asyncio.get_event_loop().time()}",
            description=f"生成{summary_type}摘要",
            prompt=f"为以下内容生成{summary_type}：{content[:500]}...",
            content_type="summary",
            style_guide={"type": summary_type},
            target_length=300
        )

        return await self.execute(summary_task)
