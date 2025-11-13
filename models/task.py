"""
任务数据模型
定义WriteHERE系统的任务相关数据结构
"""

from enum import Enum
from typing import List, Dict, Any, Optional
from pydantic import BaseModel
from datetime import datetime

class TaskType(Enum):
    """任务类型枚举"""
    RETRIEVAL = "retrieval"      # 🔍 检索任务
    REASONING = "reasoning"      # 🧠 推理任务
    COMPOSITION = "composition"  # ✍️ 组成任务

class TaskStatus(Enum):
    """任务状态枚举"""
    PENDING = "pending"          # 等待中
    RUNNING = "running"          # 执行中
    COMPLETED = "completed"      # 已完成
    FAILED = "failed"           # 失败
    CANCELLED = "cancelled"     # 已取消

class Task(BaseModel):
    """任务基础模型"""
    id: str
    type: TaskType
    description: str
    prompt: str
    dependencies: List[str] = []  # 依赖的任务ID列表
    status: TaskStatus = TaskStatus.PENDING
    created_at: datetime = datetime.now()
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    result: Optional[Any] = None
    error: Optional[str] = None
    metadata: Dict[str, Any] = {}

class RetrievalTask(Task):
    """检索任务"""
    type: TaskType = TaskType.RETRIEVAL
    search_queries: List[str] = []
    sources: List[str] = []  # 搜索来源
    max_results: int = 10

class ReasoningTask(Task):
    """推理任务"""
    type: TaskType = TaskType.REASONING
    context_data: Dict[str, Any] = {}
    reasoning_steps: List[str] = []
    logic_chain: List[Dict[str, Any]] = []

class CompositionTask(Task):
    """组成任务"""
    type: TaskType = TaskType.COMPOSITION
    content_type: str = "text"  # text, markdown, html, etc.
    style_guide: Dict[str, Any] = {}
    target_length: Optional[int] = None
    references: List[str] = []

class TaskResult(BaseModel):
    """任务结果模型"""
    task_id: str
    success: bool
    data: Any
    metadata: Dict[str, Any] = {}
    execution_time: float = 0.0
    tokens_used: Optional[int] = None
