"""
WriteHERE - AI写作助手
基于WriteHERE架构的简化版实现
"""

__version__ = "1.0.0"
__description__ = "基于WriteHERE架构的AI写作助手"

from .main import create_app
from .core.workflow_engine import WorkflowEngine
from .integrations.model_manager import ModelManager

__all__ = [
    "create_app",
    "WorkflowEngine",
    "ModelManager"
]
