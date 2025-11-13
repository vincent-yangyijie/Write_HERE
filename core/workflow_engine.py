"""
工作流引擎
WriteHERE系统的核心引擎，负责工作流管理和任务编排
基于WBS工作分解结构实现完整的写作工作流
"""

import asyncio
from typing import List, Dict, Any, Optional
import uuid

import os
import sys

# 添加项目根目录到Python路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from models.workflow import (
    WorkflowContext, WorkflowExecution, WorkflowStatus, WorkflowStep,
    TaskGraph, TaskNode, TaskStatus
)
from models.task import Task, TaskType, TaskResult
from agents.search_agent import SearchAgent
from agents.reasoning_agent import ReasoningAgent
from agents.composition_agent import CompositionAgent
from integrations.model_manager import ModelManager, ModelProvider

class WorkflowEngine:
    """工作流引擎 - WriteHERE核心"""

    def __init__(self, model_manager: Optional[ModelManager] = None):
        """初始化工作流引擎"""
        self.model_manager = model_manager or ModelManager()
        self.active_workflows: Dict[str, WorkflowExecution] = {}

        # 初始化代理
        self.search_agent = SearchAgent(self.model_manager)
        self.reasoning_agent = ReasoningAgent(self.model_manager)
        self.composition_agent = CompositionAgent(self.model_manager)

    async def execute_workflow(self, user_prompt: str, session_id: Optional[str] = None) -> Dict[str, Any]:
        """
        执行完整的工作流 (基于WBS)

        Args:
            user_prompt: 用户写作提示
            session_id: 会话ID

        Returns:
            工作流执行结果
        """
        workflow_id = session_id or f"workflow_{uuid.uuid4().hex[:8]}"

        try:
            # 1. 用户提示 - 初始化工作流上下文
            context = WorkflowContext(
                session_id=workflow_id,
                user_prompt=user_prompt,
                current_step=WorkflowStep.USER_PROMPT
            )

            # 2. 任务图创建
            context = await self._create_task_graph(context)

            # 创建工作流执行记录
            execution = WorkflowExecution(
                workflow_id=workflow_id,
                context=context,
                status=WorkflowStatus.RUNNING,
                start_time=asyncio.get_event_loop().time()
            )

            self.active_workflows[workflow_id] = execution

            # 3. 递归任务分解
            context = await self._recursive_task_decomposition(context)

            # 4. 动态任务集成
            final_result = await self._dynamic_task_integration(context)

            # 5. 自适应规划（如果需要）
            if self._needs_adaptive_planning(context):
                context = await self._adaptive_planning(context)
                # 重新执行优化后的计划
                final_result = await self._dynamic_task_integration(context)

            # 6. 内容生成 - 返回最终结果
            execution.status = WorkflowStatus.COMPLETED
            execution.end_time = asyncio.get_event_loop().time()
            execution.total_tasks = len(context.task_graph.nodes) if context.task_graph else 0
            execution.completed_tasks = sum(1 for node in context.task_graph.nodes.values()
                                          if node.task.status == TaskStatus.COMPLETED) if context.task_graph else 0

            return {
                "workflow_id": workflow_id,
                "status": "completed",
                "result": final_result,
                "execution_stats": {
                    "total_tasks": execution.total_tasks,
                    "completed_tasks": execution.completed_tasks,
                    "execution_time": execution.end_time - execution.start_time,
                    "current_step": context.current_step.value
                }
            }

        except Exception as e:
            # 错误处理
            if workflow_id in self.active_workflows:
                self.active_workflows[workflow_id].status = WorkflowStatus.FAILED

            return {
                "workflow_id": workflow_id,
                "status": "failed",
                "error": str(e),
                "result": None
            }

    async def _create_task_graph(self, context: WorkflowContext) -> WorkflowContext:
        """
        2. 任务图创建
        分析用户提示，创建初始任务图

        Args:
            context: 工作流上下文

        Returns:
            更新后的上下文
        """
        context.current_step = WorkflowStep.TASK_GRAPH_CREATION

        # 使用推理代理分析用户需求
        analysis_result = await self.reasoning_agent.analyze_problem(
            problem_description=context.user_prompt,
            context={"task_type": "writing_workflow"}
        )

        if not analysis_result.success:
            # 安全提取错误信息（metadata 可能是 dict 或 str）
            meta = analysis_result.metadata
            err_text = None
            try:
                if isinstance(meta, dict):
                    err_text = meta.get("error", "Unknown error")
                else:
                    err_text = str(meta)
            except Exception:
                err_text = "Unknown error"

            # 记录错误并使用默认任务图继续工作流
            task_graph = await self._build_initial_task_graph(context.user_prompt, analysis_result.data or {})
            context.task_graph = task_graph
            context.results["task_analysis"] = {"error": err_text}
            return context

        # 基于分析结果创建任务图
        task_graph = await self._build_initial_task_graph(context.user_prompt, analysis_result.data)

        context.task_graph = task_graph
        context.results["task_analysis"] = analysis_result.data

        return context

    async def _build_initial_task_graph(self, user_prompt: str, analysis: Dict[str, Any]) -> TaskGraph:
        """
        构建初始任务图

        Args:
            user_prompt: 用户提示
            analysis: 需求分析结果

        Returns:
            任务图
        """
        graph_id = f"graph_{uuid.uuid4().hex[:8]}"

        # 先创建推理任务，作为根节点
        reasoning_task = Task(
            id=f"reason_{uuid.uuid4().hex[:6]}",
            type=TaskType.REASONING,
            description="分析主题并制定写作计划",
            prompt=f"分析写作写作主题：{user_prompt}",
            status=TaskStatus.PENDING
        )

        # 构建任务图并设置根任务ID
        task_graph = TaskGraph(
            graph_id=graph_id,
            root_task_id=reasoning_task.id
        )

        # 将根任务加入图
        task_graph.add_node(TaskNode(
            task_id=reasoning_task.id,
            task=reasoning_task,
            level=0
        ))

        # 1. 检索任务 - 如果需要信息收集
        if self._needs_research(user_prompt):
            search_task = Task(
                id=f"search_{uuid.uuid4().hex[:6]}",
                type=TaskType.RETRIEVAL,
                description="收集相关信息和资料",
                prompt=f"为写作主题'{user_prompt}'收集相关信息",
                status=TaskStatus.PENDING
            )
            task_graph.add_node(TaskNode(
                task_id=search_task.id,
                task=search_task,
                level=0
            ))

        # 3. 组成任务 - 内容生成（依赖推理任务）
        composition_task = Task(
            id=f"compose_{uuid.uuid4().hex[:6]}",
            type=TaskType.COMPOSITION,
            description="生成最终内容",
            prompt=f"基于分析结果生成内容：{user_prompt}",
            status=TaskStatus.PENDING,
            dependencies=[reasoning_task.id]
        )
        task_graph.add_node(TaskNode(
            task_id=composition_task.id,
            task=composition_task,
            level=0
        ))

        return task_graph

    def _needs_research(self, prompt: str) -> bool:
        """判断是否需要检索任务"""
        # 简单的启发式判断
        research_keywords = ["研究", "分析", "调查", "数据", "信息", "资料", "最新", "趋势"]
        return any(keyword in prompt.lower() for keyword in research_keywords)

    async def _recursive_task_decomposition(self, context: WorkflowContext) -> WorkflowContext:
        """
        3. 递归任务分解
        将复杂任务分解为子任务

        Args:
            context: 工作流上下文

        Returns:
            更新后的上下文
        """
        context.current_step = WorkflowStep.RECURSIVE_DECOMPOSITION

        if not context.task_graph:
            return context

        # 递归分解每个任务
        for node in list(context.task_graph.nodes.values()):
            if node.level < 3:  # 限制递归深度
                await self._decompose_task(node, context.task_graph)

        return context

    async def _decompose_task(self, node: TaskNode, task_graph: TaskGraph):
        """
        分解单个任务

        Args:
            node: 任务节点
            task_graph: 任务图
        """
        task = node.task

        # 使用推理代理决定是否需要分解
        decomposition_prompt = f"""分析任务是否需要分解为子任务：

任务：{task.description}
类型：{task.type.value}
复杂度：{self._assess_task_complexity(task)}

如果需要分解，请列出具体的子任务。
如果不需要分解，返回"无需分解"。"""

        try:
            result = await self.model_manager.generate_text(
                prompt=decomposition_prompt,
                system_prompt="你是一个任务分解专家，擅长将复杂任务分解为可管理的子任务。",
                provider=ModelProvider.GEMINI,
                temperature=0.2
            )

            if result.success and "无需分解" not in result.data:
                # 解析子任务并添加到图中
                subtasks = self._parse_subtasks(result.data, node)
                for subtask in subtasks:
                    sub_node = TaskNode(
                        task_id=subtask.id,
                        task=subtask,
                        level=node.level + 1,
                        parent_id=node.task_id
                    )
                    task_graph.add_node(sub_node)
                    task_graph.add_edge(node.task_id, subtask.id)

                    # 更新父任务依赖
                    if subtask.id not in node.task.dependencies:
                        node.task.dependencies.append(subtask.id)

        except Exception as e:
            print(f"任务分解失败 {task.id}: {e}")

    def _assess_task_complexity(self, task: Task) -> str:
        """评估任务复杂度"""
        # 简单的复杂度评估
        description_length = len(task.description)
        if description_length > 200:
            return "高"
        elif description_length > 100:
            return "中"
        else:
            return "低"

    def _parse_subtasks(self, decomposition_text: str, parent_node: TaskNode) -> List[Task]:
        """解析分解出的子任务"""
        subtasks = []
        lines = decomposition_text.split('\n')

        for line in lines:
            line = line.strip()
            if not line or len(line) < 10:
                continue

            # 简单的子任务解析
            if any(line.startswith(prefix) for prefix in ['1.', '2.', '3.', '-', '•', '*']):
                content = line.lstrip('123456789.-•* ').strip()
                if content:
                    # 根据父任务类型确定子任务类型
                    subtask_type = parent_node.task.type

                    subtask = Task(
                        id=f"sub_{uuid.uuid4().hex[:6]}",
                        type=subtask_type,
                        description=content,
                        prompt=f"子任务：{content}",
                        status=TaskStatus.PENDING
                    )
                    subtasks.append(subtask)

        return subtasks[:5]  # 限制子任务数量

    async def _dynamic_task_integration(self, context: WorkflowContext) -> Dict[str, Any]:
        """
        4. 动态任务集成
        执行任务并整合结果

        Args:
            context: 工作流上下文

        Returns:
            整合后的结果
        """
        context.current_step = WorkflowStep.DYNAMIC_INTEGRATION

        if not context.task_graph:
            return {"error": "无任务图"}

        # 执行任务（考虑依赖关系）
        execution_results = {}
        max_iterations = 10  # 防止无限循环

        for iteration in range(max_iterations):
            executable_tasks = context.task_graph.get_executable_tasks()

            if not executable_tasks:
                break  # 没有可执行的任务

            # 并行执行可执行的任务
            execution_tasks = []
            for task in executable_tasks:
                execution_tasks.append(self._execute_single_task(task, context))

            # 等待所有任务完成
            results = await asyncio.gather(*execution_tasks, return_exceptions=True)

            # 处理结果
            for task, result in zip(executable_tasks, results):
                if isinstance(result, Exception):
                    print(f"任务执行失败 {task.id}: {result}")
                    task.status = TaskStatus.FAILED
                    execution_results[task.id] = {"error": str(result)}
                else:
                    task.status = TaskStatus.COMPLETED
                    execution_results[task.id] = result.data

        # 整合所有结果
        return await self._integrate_results(execution_results, context)

    async def _execute_single_task(self, task: Task, context: WorkflowContext) -> TaskResult:
        """
        执行单个任务

        Args:
            task: 要执行的任务
            context: 工作流上下文

        Returns:
            任务执行结果
        """
        task.status = TaskStatus.RUNNING

        try:
            if task.type == TaskType.RETRIEVAL:
                # 使用具体的检索任务类型
                from models.task import RetrievalTask
                retrieval_task = RetrievalTask(
                    id=task.id,
                    description=task.description,
                    prompt=task.prompt,
                    search_queries=self._extract_search_queries(task.prompt),
                    status=task.status
                )
                return await self.search_agent.execute(retrieval_task)

            elif task.type == TaskType.REASONING:
                from models.task import ReasoningTask
                reasoning_task = ReasoningTask(
                    id=task.id,
                    description=task.description,
                    prompt=task.prompt,
                    reasoning_steps=self._extract_reasoning_steps(task.prompt),
                    status=task.status
                )
                return await self.reasoning_agent.execute(reasoning_task)

            elif task.type == TaskType.COMPOSITION:
                from models.task import CompositionTask
                composition_task = CompositionTask(
                    id=task.id,
                    description=task.description,
                    prompt=task.prompt,
                    content_type="text",
                    status=task.status
                )
                return await self.composition_agent.execute(composition_task)

            else:
                raise ValueError(f"不支持的任务类型: {task.type}")

        except Exception as e:
            task.status = TaskStatus.FAILED
            raise e

    def _extract_search_queries(self, prompt: str) -> List[str]:
        """从提示中提取搜索查询"""
        # 简单的关键词提取
        words = prompt.split()
        queries = []
        for i in range(0, len(words), 3):  # 每3个词组成一个查询
            query = " ".join(words[i:i+3])
            if len(query) > 5:
                queries.append(query)
        return queries[:3] if queries else [prompt[:50]]

    def _extract_reasoning_steps(self, prompt: str) -> List[str]:
        """从提示中提取推理步骤"""
        # 默认推理步骤
        return [
            "分析问题背景",
            "识别关键要素",
            "评估可行性",
            "制定解决方案"
        ]

    async def _integrate_results(self, execution_results: Dict[str, Any], context: WorkflowContext) -> Dict[str, Any]:
        """
        整合执行结果

        Args:
            execution_results: 各任务的执行结果
            context: 工作流上下文

        Returns:
            整合后的最终结果
        """
        # 简单的结果整合策略
        final_result = {
            "workflow_id": context.session_id,
            "user_prompt": context.user_prompt,
            "execution_results": execution_results,
            "integrated_content": "",
            "summary": ""
        }

        # 按任务类型整合结果
        search_results = []
        reasoning_results = []
        composition_results = []

        for task_id, result in execution_results.items():
            node = context.task_graph.nodes.get(task_id) if context.task_graph else None
            if node:
                if node.task.type == TaskType.RETRIEVAL:
                    search_results.append(result)
                elif node.task.type == TaskType.REASONING:
                    reasoning_results.append(result)
                elif node.task.type == TaskType.COMPOSITION:
                    composition_results.append(result)

        # 生成整合内容
        if composition_results:
            # 如果有组成结果，直接使用
            final_result["integrated_content"] = composition_results[0].get("content", "")
        elif reasoning_results:
            # 使用推理结果生成内容
            final_result["integrated_content"] = str(reasoning_results[0])
        else:
            # 生成摘要
            final_result["integrated_content"] = f"基于搜索结果的分析：{len(search_results)} 项检索结果"

        # 生成执行摘要
        final_result["summary"] = self._generate_execution_summary(execution_results)

        return final_result

    def _generate_execution_summary(self, execution_results: Dict[str, Any]) -> str:
        """生成执行摘要"""
        total_tasks = len(execution_results)
        successful_tasks = sum(1 for result in execution_results.values()
                             if isinstance(result, dict) and "error" not in result)

        return f"工作流执行完成：{successful_tasks}/{total_tasks} 任务成功"

    def _needs_adaptive_planning(self, context: WorkflowContext) -> bool:
        """
        判断是否需要自适应规划

        Args:
            context: 工作流上下文

        Returns:
            是否需要调整
        """
        if not context.task_graph:
            return False

        # 检查失败的任务比例
        failed_tasks = sum(1 for node in context.task_graph.nodes.values()
                          if node.task.status == TaskStatus.FAILED)

        failure_rate = failed_tasks / len(context.task_graph.nodes) if context.task_graph.nodes else 0

        return failure_rate > 0.3  # 失败率超过30%需要调整

    async def _adaptive_planning(self, context: WorkflowContext) -> WorkflowContext:
        """
        5. 自适应规划
        基于执行结果调整计划

        Args:
            context: 工作流上下文

        Returns:
            调整后的上下文
        """
        context.current_step = WorkflowStep.ADAPTIVE_PLANNING

        # 分析失败的任务和原因
        failed_tasks = []
        for node in context.task_graph.nodes.values():
            if node.task.status == TaskStatus.FAILED:
                failed_tasks.append({
                    "task_id": node.task_id,
                    "type": node.task.type.value,
                    "description": node.task.description
                })

        if not failed_tasks:
            return context

        # 使用推理代理制定调整策略
        adjustment_prompt = f"""分析失败的任务并制定调整策略：

失败任务：
{failed_tasks}

当前任务图状态：
{len(context.task_graph.nodes)} 个任务节点

请制定调整策略：
1. 识别失败原因
2. 提出解决方案
3. 建议任务重新分配或参数调整"""

        try:
            result = await self.model_manager.generate_text(
                prompt=adjustment_prompt,
                system_prompt="你是一个工作流优化专家，擅长分析失败原因并制定改进策略。",
                provider=ModelProvider.GEMINI,
                temperature=0.3
            )

            if result.success:
                # 基于调整建议优化任务图
                context.task_graph = await self._apply_adaptive_adjustments(
                    context.task_graph, result.data
                )

        except Exception as e:
            print(f"自适应规划失败: {e}")

        return context

    async def _apply_adaptive_adjustments(self, task_graph: TaskGraph, adjustments: str) -> TaskGraph:
        """
        应用自适应调整

        Args:
            task_graph: 原始任务图
            adjustments: 调整建议

        Returns:
            调整后的任务图
        """
        # 简化实现：重置失败的任务状态
        for node in task_graph.nodes.values():
            if node.task.status == TaskStatus.FAILED:
                node.task.status = TaskStatus.PENDING

        return task_graph

    async def get_workflow_status(self, workflow_id: str) -> Optional[Dict[str, Any]]:
        """
        获取工作流状态

        Args:
            workflow_id: 工作流ID

        Returns:
            工作流状态信息
        """
        execution = self.active_workflows.get(workflow_id)
        if not execution:
            return None

        return {
            "workflow_id": workflow_id,
            "status": execution.status.value,
            "current_step": execution.context.current_step.value,
            "total_tasks": execution.total_tasks,
            "completed_tasks": execution.completed_tasks,
            "failed_tasks": execution.failed_tasks,
            "start_time": execution.start_time,
            "execution_time": (asyncio.get_event_loop().time() - execution.start_time) if execution.start_time else 0
        }

    def cancel_workflow(self, workflow_id: str) -> bool:
        """
        取消工作流

        Args:
            workflow_id: 工作流ID

        Returns:
            是否成功取消
        """
        execution = self.active_workflows.get(workflow_id)
        if execution and execution.status == WorkflowStatus.RUNNING:
            execution.status = WorkflowStatus.CANCELLED
            return True
        return False
