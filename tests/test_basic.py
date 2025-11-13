#!/usr/bin/env python3
"""
WriteHERE基础功能测试
"""

import asyncio
import os
import sys
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from integrations.model_manager import ModelManager
from agents.search_agent import SearchAgent
from agents.reasoning_agent import ReasoningAgent
from agents.composition_agent import CompositionAgent
from core.workflow_engine import WorkflowEngine

async def test_model_manager():
    """测试模型管理器"""
    print("🔍 测试模型管理器...")

    manager = ModelManager()

    # 测试文本生成
    result = await manager.generate_text(
        prompt="Hello, this is a test message.",
        system_prompt="You are a helpful assistant."
    )

    if result.success:
        print("✅ 模型管理器测试通过")
        print(f"   响应: {result.data[:50]}...")
    else:
        print("❌ 模型管理器测试失败")
        print(f"   错误: {result.metadata.get('error', 'Unknown error')}")

    return result.success

async def test_search_agent():
    """测试检索代理"""
    print("🔍 测试检索代理...")

    agent = SearchAgent()
    from models.task import RetrievalTask

    task = RetrievalTask(
        id="test_search",
        description="测试搜索功能",
        prompt="人工智能发展趋势",
        search_queries=["人工智能发展趋势", "AI technology trends"],
        max_results=3
    )

    result = await agent.execute(task)

    if result.success:
        print("✅ 检索代理测试通过")
        print(f"   结果数量: {len(result.data) if isinstance(result.data, list) else 1}")
    else:
        print("❌ 检索代理测试失败")
        print(f"   错误: {result.metadata.get('error', 'Unknown error')}")

    return result.success

async def test_reasoning_agent():
    """测试推理代理"""
    print("🧠 测试推理代理...")

    agent = ReasoningAgent()
    from models.task import ReasoningTask

    task = ReasoningTask(
        id="test_reasoning",
        description="测试推理功能",
        prompt="分析人工智能的潜在风险",
        reasoning_steps=[
            "识别主要风险类型",
            "评估风险严重程度",
            "提出缓解策略"
        ]
    )

    result = await agent.execute(task)

    if result.success:
        print("✅ 推理代理测试通过")
        confidence = result.data.get("confidence_score", 0)
        print(".2f"    else:
        print("❌ 推理代理测试失败")
        print(f"   错误: {result.metadata.get('error', 'Unknown error')}")

    return result.success

async def test_composition_agent():
    """测试组成代理"""
    print("✍️ 测试组成代理...")

    agent = CompositionAgent()

    result = await agent.write_article(
        topic="人工智能的应用前景",
        style="专业",
        length=500
    )

    if result.success:
        print("✅ 组成代理测试通过")
        content = result.data.get("content", "")
        print(f"   生成内容长度: {len(content)} 字符")
        if len(content) > 100:
            print(f"   内容预览: {content[:100]}...")
    else:
        print("❌ 组成代理测试失败")
        print(f"   错误: {result.metadata.get('error', 'Unknown error')}")

    return result.success

async def test_workflow_engine():
    """测试工作流引擎"""
    print("🔄 测试工作流引擎...")

    engine = WorkflowEngine()

    result = await engine.execute_workflow(
        user_prompt="写一篇简短的关于机器学习的文章"
    )

    if result["status"] == "completed":
        print("✅ 工作流引擎测试通过")
        stats = result.get("execution_stats", {})
        print(f"   执行时间: {stats.get('execution_time', 0):.2f}秒")
        print(f"   完成任务数: {stats.get('completed_tasks', 0)}")
    else:
        print("❌ 工作流引擎测试失败")
        print(f"   错误: {result.get('error', 'Unknown error')}")

    return result["status"] == "completed"

async def main():
    """主测试函数"""
    print("🚀 WriteHERE 基础功能测试")
    print("=" * 40)

    tests = [
        ("模型管理器", test_model_manager),
        ("检索代理", test_search_agent),
        ("推理代理", test_reasoning_agent),
        ("组成代理", test_composition_agent),
        ("工作流引擎", test_workflow_engine)
    ]

    results = []
    for test_name, test_func in tests:
        print(f"\n📋 执行测试: {test_name}")
        try:
            success = await test_func()
            results.append((test_name, success))
        except Exception as e:
            print(f"❌ 测试异常: {e}")
            results.append((test_name, False))

    # 汇总结果
    print("\n" + "=" * 40)
    print("📊 测试结果汇总:")

    passed = 0
    total = len(results)

    for test_name, success in results:
        status = "✅ 通过" if success else "❌ 失败"
        print(f"   {test_name}: {status}")
        if success:
            passed += 1

    print(f"\n总体结果: {passed}/{total} 项测试通过")

    if passed == total:
        print("🎉 所有测试通过！WriteHERE系统运行正常。")
    elif passed >= total * 0.7:
        print("⚠️ 大部分测试通过，系统基本正常。")
    else:
        print("❌ 测试失败较多，请检查配置和依赖。")

    return passed == total

if __name__ == "__main__":
    success = asyncio.run(main())
    exit(0 if success else 1)
