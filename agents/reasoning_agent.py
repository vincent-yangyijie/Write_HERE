"""
推理代理 (🧠 ReasoningAgent)
基于WriteHERE架构的第二种基础任务类型：分析、规划和逻辑处理
"""

import asyncio
from typing import List, Dict, Any, Optional

import os
import sys

# 添加项目根目录到Python路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from models.task import ReasoningTask, TaskResult
from integrations.model_manager import ModelManager, ModelProvider

class ReasoningAgent:
    """推理代理 - 负责分析、规划和逻辑处理任务"""

    def __init__(self, model_manager: Optional[ModelManager] = None):
        """初始化推理代理"""
        self.model_manager = model_manager or ModelManager()

    async def execute(self, task: ReasoningTask) -> TaskResult:
        """
        执行推理任务

        Args:
            task: 推理任务

        Returns:
            任务结果
        """
        try:
            task_id = task.id
            start_time = asyncio.get_event_loop().time()

            # 执行推理逻辑
            reasoning_result = await self._perform_reasoning(task)

            execution_time = asyncio.get_event_loop().time() - start_time

            return TaskResult(
                task_id=task_id,
                success=True,
                data=reasoning_result,
                metadata={
                    "reasoning_steps": task.reasoning_steps,
                    "logic_chain_length": len(task.logic_chain),
                    "context_data_keys": list(task.context_data.keys()) if task.context_data else []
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

    async def _perform_reasoning(self, task: ReasoningTask) -> Dict[str, Any]:
        """
        执行推理过程

        Args:
            task: 推理任务

        Returns:
            推理结果
        """
        # 初始化推理上下文
        reasoning_context = {
            "task_description": task.description,
            "context_data": task.context_data or {},
            "reasoning_steps": task.reasoning_steps.copy(),
            "logic_chain": task.logic_chain.copy()
        }

        # 执行推理步骤
        for step in task.reasoning_steps:
            step_result = await self._execute_reasoning_step(step, reasoning_context)
            reasoning_context["reasoning_steps"].append(step_result)

        # 生成最终结论
        final_conclusion = await self._generate_final_conclusion(reasoning_context)

        return {
            "reasoning_process": reasoning_context["reasoning_steps"],
            "logic_chain": reasoning_context["logic_chain"],
            "final_conclusion": final_conclusion,
            "confidence_score": self._calculate_confidence(reasoning_context)
        }

    async def _execute_reasoning_step(self, step: str, context: Dict[str, Any]) -> Dict[str, Any]:
        """
        执行单个推理步骤

        Args:
            step: 推理步骤描述
            context: 推理上下文

        Returns:
            步骤执行结果
        """
        system_prompt = """你是一个逻辑推理专家。请基于提供的上下文和步骤要求，进行严谨的逻辑分析。

推理原则：
1. 基于事实和证据进行分析
2. 使用逻辑推理而非直觉
3. 明确陈述假设和前提
4. 提供推理过程的详细说明
5. 评估结论的可靠性和局限性

请以结构化的方式呈现推理结果。"""

        user_prompt = f"""请执行以下推理步骤：

步骤：{step}

当前上下文：
{self._format_context_for_prompt(context)}

请提供：
1. 推理前提和假设
2. 详细的推理过程
3. 得出的结论
4. 结论的置信度评估
5. 潜在的局限性和风险"""

        try:
            result = await self.model_manager.generate_text(
                prompt=user_prompt,
                system_prompt=system_prompt,
                provider=ModelProvider.GEMINI,
                temperature=0.2  # 推理需要较低的温度
            )

            if result.success:
                return {
                    "step": step,
                    "result": result.data,
                    "tokens_used": result.tokens_used,
                    "execution_time": result.execution_time,
                    "success": True
                }
            else:
                return {
                    "step": step,
                    "result": f"推理失败: {result.metadata.get('error', 'Unknown error')}",
                    "tokens_used": 0,
                    "execution_time": 0.0,
                    "success": False
                }

        except Exception as e:
            return {
                "step": step,
                "result": f"推理步骤执行异常: {str(e)}",
                "tokens_used": 0,
                "execution_time": 0.0,
                "success": False
            }

    async def _generate_final_conclusion(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """
        生成最终结论

        Args:
            context: 完整的推理上下文

        Returns:
            最终结论
        """
        system_prompt = """你是一个综合分析专家。请基于完整的推理过程，生成最终结论。

结论应该包括：
1. 主要发现和洞察
2. 支持结论的关键证据
3. 结论的适用范围和条件
4. 建议和行动项
5. 未来研究方向"""

        user_prompt = f"""基于以下完整的推理过程，生成最终结论：

推理步骤和结果：
{self._format_reasoning_steps(context['reasoning_steps'])}

上下文数据：
{self._format_context_data(context['context_data'])}

逻辑链：
{self._format_logic_chain(context['logic_chain'])}

请提供综合性的最终结论。"""

        try:
            result = await self.model_manager.generate_text(
                prompt=user_prompt,
                system_prompt=system_prompt,
                provider=ModelProvider.GEMINI,
                temperature=0.1  # 结论生成需要更确定的输出
            )

            if result.success:
                return {
                    "conclusion": result.data,
                    "tokens_used": result.tokens_used,
                    "execution_time": result.execution_time
                }
            else:
                return {
                    "conclusion": f"无法生成最终结论: {result.metadata.get('error', 'Unknown error')}",
                    "tokens_used": 0,
                    "execution_time": 0.0
                }

        except Exception as e:
            return {
                "conclusion": f"生成最终结论时发生异常: {str(e)}",
                "tokens_used": 0,
                "execution_time": 0.0
            }

    def _calculate_confidence(self, context: Dict[str, Any]) -> float:
        """
        计算推理置信度

        Args:
            context: 推理上下文

        Returns:
            置信度分数 (0.0-1.0)
        """
        # 基于多个因素计算置信度
        confidence_factors = {
            "steps_completed": len(context.get("reasoning_steps", [])),
            "logic_chain_length": len(context.get("logic_chain", [])),
            "context_data_richness": len(str(context.get("context_data", {}))),
            "successful_steps": sum(1 for step in context.get("reasoning_steps", [])
                                  if step.get("success", False))
        }

        # 简单加权计算
        base_confidence = 0.5  # 基础置信度

        # 步骤完成度权重
        steps_weight = min(confidence_factors["steps_completed"] / 5.0, 1.0) * 0.3

        # 成功步骤权重
        if confidence_factors["steps_completed"] > 0:
            success_rate = confidence_factors["successful_steps"] / confidence_factors["steps_completed"]
            success_weight = success_rate * 0.4
        else:
            success_weight = 0.0

        # 上下文丰富度权重
        context_weight = min(confidence_factors["context_data_richness"] / 1000.0, 1.0) * 0.3

        total_confidence = base_confidence + steps_weight + success_weight + context_weight
        return min(total_confidence, 1.0)

    async def analyze_problem(self, problem_description: str, context: Optional[Dict[str, Any]] = None) -> TaskResult:
        """
        问题分析（专用推理任务）

        Args:
            problem_description: 问题描述
            context: 上下文信息

        Returns:
            分析结果
        """
        analysis_task = ReasoningTask(
            id=f"analysis_{asyncio.get_event_loop().time()}",
            description=f"分析问题: {problem_description}",
            prompt=f"请分析以下问题：{problem_description}",
            context_data=context or {},
            reasoning_steps=[
                "识别问题核心要素",
                "分析问题背景和约束条件",
                "探索可能的解决方案",
                "评估解决方案的可行性",
                "提出推荐方案"
            ]
        )

        return await self.execute(analysis_task)

    async def plan_solution(self, goal: str, constraints: List[str] = None, resources: Dict[str, Any] = None) -> TaskResult:
        """
        解决方案规划（专用推理任务）

        Args:
            goal: 目标描述
            constraints: 约束条件
            resources: 可用资源

        Returns:
            规划结果
        """
        context_data = {
            "goal": goal,
            "constraints": constraints or [],
            "resources": resources or {}
        }

        planning_task = ReasoningTask(
            id=f"planning_{asyncio.get_event_loop().time()}",
            description=f"规划解决方案: {goal}",
            prompt=f"为以下目标制定解决方案：{goal}",
            context_data=context_data,
            reasoning_steps=[
                "明确目标和成功标准",
                "分析约束条件和可用资源",
                "分解任务为可管理步骤",
                "制定时间线和里程碑",
                "识别风险和缓解策略",
                "定义监控和评估机制"
            ]
        )

        return await self.execute(planning_task)

    def _format_context_for_prompt(self, context: Dict[str, Any]) -> str:
        """格式化上下文用于提示"""
        formatted = []

        if context.get("context_data"):
            formatted.append(f"上下文数据: {context['context_data']}")

        if context.get("reasoning_steps"):
            formatted.append(f"已完成的推理步骤: {len(context['reasoning_steps'])} 步")

        if context.get("logic_chain"):
            formatted.append(f"逻辑链: {context['logic_chain']}")

        return "\n".join(formatted) if formatted else "无额外上下文"

    def _format_reasoning_steps(self, steps: List[Dict[str, Any]]) -> str:
        """格式化推理步骤"""
        formatted = []
        for i, step in enumerate(steps, 1):
            status = "✓" if step.get("success", False) else "✗"
            formatted.append(f"{i}. {status} {step.get('step', 'Unknown step')}")
            if step.get("result"):
                formatted.append(f"   结果: {step['result'][:200]}...")
        return "\n".join(formatted)

    def _format_context_data(self, data: Dict[str, Any]) -> str:
        """格式化上下文数据"""
        if not data:
            return "无上下文数据"
        return "\n".join(f"- {k}: {v}" for k, v in data.items())

    def _format_logic_chain(self, chain: List[Dict[str, Any]]) -> str:
        """格式化逻辑链"""
        if not chain:
            return "无逻辑链"
        formatted = []
        for i, link in enumerate(chain, 1):
            formatted.append(f"{i}. {link.get('description', '逻辑步骤')}")
        return "\n".join(formatted)
