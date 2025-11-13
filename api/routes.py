"""
WriteHERE API路由
提供RESTful API接口
"""

import os
import sys
from fastapi import APIRouter, HTTPException, BackgroundTasks
from pydantic import BaseModel
from typing import Optional, Dict, Any
import asyncio

# 添加项目根目录到Python路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.workflow_engine import WorkflowEngine

router = APIRouter()

# 全局工作流引擎实例
workflow_engine = WorkflowEngine()

class WritingRequest(BaseModel):
    """写作请求模型"""
    prompt: str
    session_id: Optional[str] = None
    options: Optional[Dict[str, Any]] = None

class TaskRequest(BaseModel):
    """任务请求模型"""
    task_type: str  # "search", "reasoning", "composition"
    prompt: str
    parameters: Optional[Dict[str, Any]] = None

class WorkflowStatusResponse(BaseModel):
    """工作流状态响应"""
    workflow_id: str
    status: str
    current_step: str
    total_tasks: int
    completed_tasks: int
    failed_tasks: int
    execution_time: float
    progress_percentage: float

@router.post("/write", response_model=Dict[str, Any])
async def create_writing(request: WritingRequest, background_tasks: BackgroundTasks):
    """
    创建写作任务

    Args:
        request: 写作请求
        background_tasks: 后台任务

    Returns:
        工作流执行结果
    """
    try:
        # 异步执行工作流
        result = await workflow_engine.execute_workflow(
            user_prompt=request.prompt,
            session_id=request.session_id
        )

        return result

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"写作任务执行失败: {str(e)}")

@router.post("/task/{task_type}", response_model=Dict[str, Any])
async def execute_task(task_type: str, request: TaskRequest):
    """
    执行单个任务

    Args:
        task_type: 任务类型
        request: 任务请求

    Returns:
        任务执行结果
    """
    try:
        # 安全处理可选参数
        params = request.parameters or {}

        if task_type == "search":
            from agents.search_agent import SearchAgent
            from models.task import RetrievalTask

            agent = SearchAgent()
            task = RetrievalTask(
                id=f"api_search_{asyncio.get_event_loop().time()}",
                description=request.prompt,
                prompt=request.prompt,
                search_queries=params.get("search_queries", [request.prompt]),
                sources=params.get("sources", []),
                max_results=params.get("max_results", 10)
            )
            result = await agent.execute(task)

        elif task_type == "reasoning":
            from agents.reasoning_agent import ReasoningAgent
            from models.task import ReasoningTask

            agent = ReasoningAgent()
            default_steps = [
                "识别问题核心要素",
                "分析背景与约束条件",
                "提出可能方案",
                "评估可行性与风险",
                "给出结论与建议"
            ]
            task = ReasoningTask(
                id=f"api_reason_{asyncio.get_event_loop().time()}",
                description=request.prompt,
                prompt=request.prompt,
                reasoning_steps=(params.get("reasoning_steps") or default_steps),
                context_data=params.get("context_data", {})
            )
            result = await agent.execute(task)

        elif task_type == "composition":
            from agents.composition_agent import CompositionAgent
            from models.task import CompositionTask

            agent = CompositionAgent()
            task = CompositionTask(
                id=f"api_compose_{asyncio.get_event_loop().time()}",
                description=request.prompt,
                prompt=request.prompt,
                content_type=params.get("content_type", "text"),
                style_guide=params.get("style_guide", {}),
                target_length=params.get("target_length")
            )
            result = await agent.execute(task)

        else:
            raise HTTPException(status_code=400, detail=f"不支持的任务类型: {task_type}")

        return {
            "task_id": result.task_id,
            "success": result.success,
            "data": result.data,
            "execution_time": result.execution_time,
            "tokens_used": result.tokens_used
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"任务执行失败: {str(e)}")

@router.get("/workflow/{workflow_id}/status", response_model=WorkflowStatusResponse)
async def get_workflow_status(workflow_id: str):
    """
    获取工作流状态

    Args:
        workflow_id: 工作流ID

    Returns:
        工作流状态
    """
    try:
        status = await workflow_engine.get_workflow_status(workflow_id)

        if not status:
            raise HTTPException(status_code=404, detail="工作流不存在")

        # 计算进度百分比
        total_tasks = status["total_tasks"]
        completed_tasks = status["completed_tasks"]
        progress_percentage = (completed_tasks / total_tasks * 100) if total_tasks > 0 else 0

        return WorkflowStatusResponse(
            workflow_id=status["workflow_id"],
            status=status["status"],
            current_step=status["current_step"],
            total_tasks=total_tasks,
            completed_tasks=completed_tasks,
            failed_tasks=status["failed_tasks"],
            execution_time=status["execution_time"],
            progress_percentage=progress_percentage
        )

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取工作流状态失败: {str(e)}")

@router.delete("/workflow/{workflow_id}")
async def cancel_workflow(workflow_id: str):
    """
    取消工作流

    Args:
        workflow_id: 工作流ID

    Returns:
        取消结果
    """
    try:
        success = workflow_engine.cancel_workflow(workflow_id)

        if not success:
            raise HTTPException(status_code=400, detail="无法取消工作流（可能已完成或不存在）")

        return {"message": "工作流已取消", "workflow_id": workflow_id}

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"取消工作流失败: {str(e)}")

@router.get("/models", response_model=Dict[str, Any])
async def get_available_models():
    """
    获取可用模型列表

    Returns:
        模型列表
    """
    try:
        from integrations.model_manager import ModelManager
        manager = ModelManager()
        models = await manager.get_available_models()

        return {
            "models": models,
            "providers": [p.value for p in manager.get_available_providers()]
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取模型列表失败: {str(e)}")

@router.get("/health")
async def health_check():
    """
    健康检查

    Returns:
        健康状态
    """
    return {
        "status": "healthy",
        "service": "WriteHERE",
        "version": "1.0.0",
        "timestamp": asyncio.get_event_loop().time()
    }

@router.post("/test/{component}")
async def test_component(component: str):
    """
    测试组件功能

    Args:
        component: 要测试的组件

    Returns:
        测试结果
    """
    try:
        if component == "models":
            # 测试模型连接
            from integrations.model_manager import ModelManager
            manager = ModelManager()

            test_result = await manager.generate_text(
                prompt="Hello, this is a test.",
                provider=None  # 使用默认提供商
            )

            return {
                "component": "models",
                "status": "success" if test_result.success else "failed",
                "response": test_result.data if test_result.success else test_result.metadata.get("error")
            }

        elif component == "agents":
            # 测试代理
            from agents.composition_agent import CompositionAgent

            agent = CompositionAgent()
            result = await agent.write_article("测试文章", style="简洁", length=200)

            return {
                "component": "agents",
                "status": "success" if result.success else "failed",
                "response_length": len(result.data.get("content", "")) if result.success else 0
            }

        elif component == "workflow":
            # 测试工作流
            result = await workflow_engine.execute_workflow("写一篇关于人工智能的简短文章")

            return {
                "component": "workflow",
                "status": result["status"],
                "execution_time": result.get("execution_stats", {}).get("execution_time", 0)
            }

        else:
            raise HTTPException(status_code=400, detail=f"不支持的测试组件: {component}")

    except Exception as e:
        return {
            "component": component,
            "status": "error",
            "error": str(e)
        }
