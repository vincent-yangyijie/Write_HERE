"""
工作流数据模型
定义WriteHERE系统的工作流和任务图相关数据结构
"""

from enum import Enum
from typing import List, Dict, Any, Optional
from pydantic import BaseModel
from datetime import datetime
import networkx as nx

from .task import Task, TaskType, TaskStatus

class WorkflowStatus(Enum):
    """工作流状态枚举"""
    INITIALIZED = "initialized"  # 已初始化
    RUNNING = "running"         # 运行中
    COMPLETED = "completed"     # 已完成
    FAILED = "failed"          # 失败
    CANCELLED = "cancelled"    # 已取消

class WorkflowStep(Enum):
    """工作流步骤枚举 (基于WBS)"""
    USER_PROMPT = "user_prompt"                    # 1. 用户提示
    TASK_GRAPH_CREATION = "task_graph_creation"    # 2. 任务图创建
    RECURSIVE_DECOMPOSITION = "recursive_decomp"   # 3. 递归任务分解
    RETRIEVAL_EXECUTION = "retrieval_exec"         # 3.1 检索执行
    REASONING_EXECUTION = "reasoning_exec"         # 3.2 推理执行
    COMPOSITION_EXECUTION = "composition_exec"     # 3.3 组成执行
    DYNAMIC_INTEGRATION = "dynamic_integration"    # 4. 动态任务集成
    ADAPTIVE_PLANNING = "adaptive_planning"        # 5. 自适应规划
    CONTENT_GENERATION = "content_generation"      # 6. 内容生成

class TaskNode(BaseModel):
    """任务图节点"""
    task_id: str
    task: Task
    level: int = 0  # 递归层级
    parent_id: Optional[str] = None
    children_ids: List[str] = []
    execution_order: int = 0

class TaskGraph(BaseModel):
    """任务图模型"""
    graph_id: str
    root_task_id: str
    nodes: Dict[str, TaskNode] = {}
    edges: List[tuple] = []  # (from_task_id, to_task_id)
    network_graph: Optional[Any] = None  # NetworkX图对象

    def add_node(self, node: TaskNode):
        """添加节点"""
        self.nodes[node.task_id] = node

    def add_edge(self, from_id: str, to_id: str):
        """添加边"""
        self.edges.append((from_id, to_id))

    def get_executable_tasks(self) -> List[Task]:
        """获取可执行的任务（依赖已满足）"""
        executable = []
        for node in self.nodes.values():
            if node.task.status == TaskStatus.PENDING:
                # 检查依赖是否都已完成
                deps_satisfied = all(
                    self.nodes[dep_id].task.status == TaskStatus.COMPLETED
                    for dep_id in node.task.dependencies
                )
                if deps_satisfied:
                    executable.append(node.task)
        return executable

    def get_task_chain(self, task_id: str) -> List[Task]:
        """获取任务链（从根到指定任务）"""
        chain = []
        current = self.nodes.get(task_id)
        while current:
            chain.insert(0, current.task)
            if current.parent_id:
                current = self.nodes.get(current.parent_id)
            else:
                break
        return chain

class WorkflowContext(BaseModel):
    """工作流上下文"""
    session_id: str
    user_prompt: str
    current_step: WorkflowStep = WorkflowStep.USER_PROMPT
    task_graph: Optional[TaskGraph] = None
    results: Dict[str, Any] = {}
    metadata: Dict[str, Any] = {}
    created_at: datetime = datetime.now()
    updated_at: datetime = datetime.now()

class WorkflowExecution(BaseModel):
    """工作流执行记录"""
    workflow_id: str
    context: WorkflowContext
    status: WorkflowStatus = WorkflowStatus.INITIALIZED
    start_time: Optional[float] = None
    end_time: Optional[float] = None
    total_tasks: int = 0
    completed_tasks: int = 0
    failed_tasks: int = 0
    execution_metrics: Dict[str, Any] = {}

class AdaptivePlanningResult(BaseModel):
    """自适应规划结果"""
    original_plan: TaskGraph
    feedback_data: Dict[str, Any]
    adjustments: List[Dict[str, Any]]  # 调整记录
    new_plan: TaskGraph
    reasoning: str  # 调整原因
