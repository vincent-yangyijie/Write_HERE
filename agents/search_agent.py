"""
检索代理 (🔍 SearchAgent)
基于WriteHERE架构的第一种基础任务类型：信息收集和搜索
"""

import asyncio
import re
from typing import List, Dict, Any, Optional
from urllib.parse import urlparse, urljoin
import httpx

import os
import sys

# 添加项目根目录到Python路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from models.task import RetrievalTask, TaskResult
from integrations.model_manager import ModelManager, ModelProvider

class SearchAgent:
    """检索代理 - 负责信息收集和搜索任务"""

    def __init__(self, model_manager: Optional[ModelManager] = None):
        """初始化检索代理"""
        self.model_manager = model_manager or ModelManager()
        self.client = httpx.AsyncClient(
            headers={
                "User-Agent": "WriteHERE-SearchAgent/1.0"
            },
            timeout=30.0
        )

    async def execute(self, task: RetrievalTask) -> TaskResult:
        """
        执行检索任务

        Args:
            task: 检索任务

        Returns:
            任务结果
        """
        try:
            task_id = task.id
            start_time = asyncio.get_event_loop().time()

            # 执行检索逻辑
            results = await self._perform_search(task)

            execution_time = asyncio.get_event_loop().time() - start_time

            return TaskResult(
                task_id=task_id,
                success=True,
                data=results,
                metadata={
                    "search_queries": task.search_queries,
                    "sources": task.sources,
                    "max_results": task.max_results,
                    "results_count": len(results)
                },
                execution_time=execution_time,
                tokens_used=0  # 检索任务不消耗LLM tokens
            )

        except Exception as e:
            return TaskResult(
                task_id=task.id,
                success=False,
                data=None,
                metadata={"error": str(e)},
                execution_time=0.0
            )

    async def _perform_search(self, task: RetrievalTask) -> List[Dict[str, Any]]:
        """
        执行搜索操作

        Args:
            task: 检索任务

        Returns:
            搜索结果列表
        """
        all_results = []

        # 对每个搜索查询执行搜索
        for query in task.search_queries:
            try:
                # 使用AI生成搜索策略
                search_strategy = await self._generate_search_strategy(query, task.sources)

                # 执行实际搜索
                results = await self._execute_search_query(query, search_strategy, task.max_results)

                all_results.extend(results)

                # 限制总结果数量
                if len(all_results) >= task.max_results:
                    break

            except Exception as e:
                print(f"搜索查询失败 '{query}': {e}")
                continue

        # 去重和排序
        all_results = self._deduplicate_results(all_results)
        all_results = all_results[:task.max_results]

        return all_results

    async def _generate_search_strategy(self, query: str, sources: List[str]) -> Dict[str, Any]:
        """
        使用AI生成搜索策略

        Args:
            query: 搜索查询
            sources: 指定的来源

        Returns:
            搜索策略
        """
        system_prompt = """你是一个搜索策略专家。请根据用户查询设计最佳的搜索策略。

请考虑：
1. 查询的关键概念和关键词
2. 最相关的搜索来源和平台
3. 搜索查询的优化方式
4. 结果过滤和排序标准

请以JSON格式返回搜索策略：
{
    "keywords": ["关键词1", "关键词2"],
    "search_engines": ["google", "bing", "duckduckgo"],
    "sources": ["academic", "news", "blogs"],
    "filters": ["recent", "high_quality"],
    "expansion_queries": ["扩展查询1", "扩展查询2"]
}"""

        user_prompt = f"请为以下搜索查询设计搜索策略：\n\n查询：{query}\n\n指定来源：{sources if sources else '无限制'}"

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
                strategy_text = result.data.strip()
                # 提取JSON部分
                json_match = re.search(r'\{.*\}', strategy_text, re.DOTALL)
                if json_match:
                    return json.loads(json_match.group())
                else:
                    # 如果解析失败，使用默认策略
                    return self._get_default_search_strategy(query, sources)
            else:
                return self._get_default_search_strategy(query, sources)

        except Exception as e:
            print(f"生成搜索策略失败: {e}")
            return self._get_default_search_strategy(query, sources)

    def _get_default_search_strategy(self, query: str, sources: List[str]) -> Dict[str, Any]:
        """获取默认搜索策略"""
        # 提取关键词
        keywords = re.findall(r'\b\w+\b', query.lower())
        keywords = list(set(keywords))[:5]  # 最多5个关键词

        return {
            "keywords": keywords,
            "search_engines": ["google", "bing"],
            "sources": sources if sources else ["web"],
            "filters": ["relevant"],
            "expansion_queries": []
        }

    async def _execute_search_query(self,
                                   query: str,
                                   strategy: Dict[str, Any],
                                   max_results: int) -> List[Dict[str, Any]]:
        """
        执行具体的搜索查询

        Args:
            query: 搜索查询
            strategy: 搜索策略
            max_results: 最大结果数

        Returns:
            搜索结果
        """
        # 注意：这里是模拟搜索，实际实现需要集成真实的搜索API
        # 例如：Google Custom Search API, Bing Search API, 或者网页爬虫

        results = []

        # 模拟搜索结果（实际项目中需要替换为真实搜索API）
        for i in range(min(max_results, 5)):  # 最多5个模拟结果
            result = {
                "title": f"搜索结果 {i+1}: {query}",
                "url": f"https://example.com/result{i+1}",
                "snippet": f"这是关于'{query}'的搜索结果摘要。包含关键词：{', '.join(strategy.get('keywords', []))}",
                "source": strategy.get("sources", ["web"])[0],
                "relevance_score": 0.8 - (i * 0.1),  # 相关性递减
                "timestamp": "2024-01-01T00:00:00Z"
            }
            results.append(result)

        # 实际项目中，这里应该调用真实的搜索API
        # 例如：
        # results = await self._search_google(query, strategy)
        # results.extend(await self._search_bing(query, strategy))

        return results

    async def _search_web_content(self, urls: List[str]) -> List[Dict[str, Any]]:
        """
        搜索网页内容（可选功能）

        Args:
            urls: 要搜索的URL列表

        Returns:
            网页内容结果
        """
        contents = []

        for url in urls[:5]:  # 限制并发请求数量
            try:
                response = await self.client.get(url)
                if response.status_code == 200:
                    # 提取网页内容（简化版）
                    content = self._extract_content_from_html(response.text)
                    contents.append({
                        "url": url,
                        "content": content,
                        "status": "success"
                    })
                else:
                    contents.append({
                        "url": url,
                        "content": "",
                        "status": f"HTTP {response.status_code}"
                    })
            except Exception as e:
                contents.append({
                    "url": url,
                    "content": "",
                    "status": f"Error: {str(e)}"
                })

        return contents

    def _extract_content_from_html(self, html: str) -> str:
        """从HTML中提取主要内容（简化版）"""
        # 移除HTML标签
        clean_text = re.sub(r'<[^>]+>', '', html)
        # 移除多余空白
        clean_text = re.sub(r'\s+', ' ', clean_text).strip()
        # 截取前1000字符
        return clean_text[:1000] + "..." if len(clean_text) > 1000 else clean_text

    def _deduplicate_results(self, results: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """去重搜索结果"""
        seen_urls = set()
        deduplicated = []

        for result in results:
            url = result.get("url", "")
            if url not in seen_urls:
                seen_urls.add(url)
                deduplicated.append(result)

        return deduplicated

    async def close(self):
        """关闭客户端"""
        await self.client.aclose()
