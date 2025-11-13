"""
上下文管理数据模型
定义WriteHERE系统的上下文管理和状态维护
"""

from enum import Enum
from typing import List, Dict, Any, Optional
from pydantic import BaseModel
from datetime import datetime

class ContextScope(Enum):
    """上下文作用域枚举"""
    SESSION = "session"      # 会话级上下文
    WORKFLOW = "workflow"    # 工作流级上下文
    TASK = "task"           # 任务级上下文
    AGENT = "agent"         # 代理级上下文

class ContextEntry(BaseModel):
    """上下文条目"""
    key: str
    value: Any
    scope: ContextScope
    created_at: datetime = datetime.now()
    updated_at: datetime = datetime.now()
    ttl: Optional[int] = None  # 生存时间（秒）
    metadata: Dict[str, Any] = {}

class ContextStack(BaseModel):
    """上下文栈"""
    session_id: str
    entries: List[ContextEntry] = []
    max_size: int = 1000

    def push(self, entry: ContextEntry):
        """压入上下文条目"""
        if len(self.entries) >= self.max_size:
            # 移除最旧的条目
            self.entries.pop(0)
        self.entries.append(entry)

    def pop(self, scope: Optional[ContextScope] = None) -> Optional[ContextEntry]:
        """弹出上下文条目"""
        if not self.entries:
            return None

        if scope:
            # 从后往前查找指定作用域的条目
            for i in range(len(self.entries) - 1, -1, -1):
                if self.entries[i].scope == scope:
                    return self.entries.pop(i)
        else:
            return self.entries.pop()

        return None

    def get(self, key: str, scope: Optional[ContextScope] = None) -> Optional[ContextEntry]:
        """获取上下文条目"""
        # 从后往前查找（最新的优先）
        for entry in reversed(self.entries):
            if entry.key == key and (scope is None or entry.scope == scope):
                # 检查是否过期
                if entry.ttl:
                    age = (datetime.now() - entry.created_at).total_seconds()
                    if age > entry.ttl:
                        continue
                return entry
        return None

    def get_all(self, scope: Optional[ContextScope] = None) -> List[ContextEntry]:
        """获取所有上下文条目"""
        if scope:
            return [entry for entry in self.entries if entry.scope == scope]
        return self.entries.copy()

class ConversationContext(BaseModel):
    """对话上下文"""
    session_id: str
    messages: List[Dict[str, Any]] = []
    max_messages: int = 50

    def add_message(self, role: str, content: str, metadata: Dict[str, Any] = None):
        """添加消息"""
        message = {
            "role": role,
            "content": content,
            "timestamp": datetime.now(),
            "metadata": metadata or {}
        }

        if len(self.messages) >= self.max_messages:
            self.messages.pop(0)

        self.messages.append(message)

    def get_recent_messages(self, limit: int = 10) -> List[Dict[str, Any]]:
        """获取最近的消息"""
        return self.messages[-limit:] if limit > 0 else self.messages

    def clear(self):
        """清空消息历史"""
        self.messages.clear()

class TaskExecutionContext(BaseModel):
    """任务执行上下文"""
    task_id: str
    workflow_id: str
    agent_context: Dict[str, Any] = {}
    execution_history: List[Dict[str, Any]] = []
    intermediate_results: Dict[str, Any] = {}
    error_context: Dict[str, Any] = {}

    def record_execution(self, step: str, result: Any, metadata: Dict[str, Any] = None):
        """记录执行步骤"""
        record = {
            "step": step,
            "result": result,
            "timestamp": datetime.now(),
            "metadata": metadata or {}
        }
        self.execution_history.append(record)

    def set_intermediate_result(self, key: str, value: Any):
        """设置中间结果"""
        self.intermediate_results[key] = value

    def get_intermediate_result(self, key: str) -> Optional[Any]:
        """获取中间结果"""
        return self.intermediate_results.get(key)

class GlobalContextManager(BaseModel):
    """全局上下文管理器"""
    contexts: Dict[str, ContextStack] = {}
    conversations: Dict[str, ConversationContext] = {}
    task_contexts: Dict[str, TaskExecutionContext] = {}

    def get_context_stack(self, session_id: str) -> ContextStack:
        """获取上下文栈"""
        if session_id not in self.contexts:
            self.contexts[session_id] = ContextStack(session_id=session_id)
        return self.contexts[session_id]

    def get_conversation(self, session_id: str) -> ConversationContext:
        """获取对话上下文"""
        if session_id not in self.conversations:
            self.conversations[session_id] = ConversationContext(session_id=session_id)
        return self.conversations[session_id]

    def get_task_context(self, task_id: str) -> TaskExecutionContext:
        """获取任务执行上下文"""
        return self.task_contexts.get(task_id)

    def create_task_context(self, task_id: str, workflow_id: str) -> TaskExecutionContext:
        """创建任务执行上下文"""
        context = TaskExecutionContext(
            task_id=task_id,
            workflow_id=workflow_id
        )
        self.task_contexts[task_id] = context
        return context

    def cleanup_expired_contexts(self):
        """清理过期上下文"""
        current_time = datetime.now()

        # 清理上下文栈中的过期条目
        for stack in self.contexts.values():
            stack.entries = [
                entry for entry in stack.entries
                if not entry.ttl or (current_time - entry.created_at).total_seconds() <= entry.ttl
            ]

    def clear_session(self, session_id: str):
        """清空会话上下文"""
        if session_id in self.contexts:
            del self.contexts[session_id]
        if session_id in self.conversations:
            del self.conversations[session_id]

        # 清理相关的任务上下文
        task_ids_to_remove = [
            task_id for task_id, context in self.task_contexts.items()
            if context.workflow_id.startswith(session_id)
        ]
        for task_id in task_ids_to_remove:
            del self.task_contexts[task_id]
