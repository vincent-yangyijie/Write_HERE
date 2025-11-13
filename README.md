# WriteHERE - AI写作助手

基于WriteHERE架构的简化版AI写作助手，支持三种异构任务类型：检索(🔍)、推理(🧠)、组成(✍️)。

## 📖 项目简介

WriteHERE是一个基于WriteHERE架构设计的AI写作助手，严格遵循三种基础任务类型的设计理念：

- **🔍 检索 (Search)**: 信息收集和搜索任务
- **🧠 推理 (Reasoning)**: 分析、规划和逻辑处理任务
- **✍️ 组成 (Composition)**: 内容生成和写作任务

系统支持递归任务分解和动态集成，能够根据用户需求自动编排和执行复杂的工作流。

## 🏗️ 系统架构

```
WriteHERE/
├── core/                    # 核心引擎
│   └── workflow_engine.py   # 工作流引擎 (WBS结构)
├── agents/                  # 三种基础代理
│   ├── search_agent.py      # 🔍 检索代理
│   ├── reasoning_agent.py   # 🧠 推理代理
│   └── composition_agent.py # ✍️ 组成代理
├── models/                  # 数据模型
│   ├── task.py             # 任务数据结构
│   ├── workflow.py         # 工作流数据结构
│   └── context.py          # 上下文管理
├── integrations/           # 模型集成
│   ├── gemini_client.py    # Gemini 2.0 Flash
│   ├── openrouter_client.py # OpenRouter
│   └── model_manager.py    # 模型管理器
├── api/                    # API接口
│   └── routes.py           # RESTful API
├── utils/                  # 工具函数
├── config/                 # 配置管理
├── tests/                  # 测试
├── main.py                 # 主应用
└── requirements.txt        # 依赖包
```

## 🚀 快速开始

### 1. 环境准备

```bash
# 安装依赖
pip install -r requirements.txt

# 设置API密钥 (至少设置一个)
export GEMINI_API_KEY="your-gemini-api-key"
export OPENROUTER_API_KEY="your-openrouter-api-key"
```

### 2. 启动服务

```bash
# 启动WriteHERE服务
python main.py
```

服务将在 `http://localhost:8000` 启动，提供以下端点：

- API文档: `http://localhost:8000/docs`
- 健康检查: `http://localhost:8000/api/v1/health`

### 3. 使用示例

#### 基础写作任务
```bash
curl -X POST "http://localhost:8000/api/v1/write" \
  -H "Content-Type: application/json" \
  -d '{"prompt": "写一篇关于人工智能发展趋势的文章"}'
```

#### 单独执行任务
```bash
# 检索任务
curl -X POST "http://localhost:8000/api/v1/task/search" \
  -H "Content-Type: application/json" \
  -d '{"prompt": "人工智能最新研究", "parameters": {"max_results": 5}}'

# 推理任务
curl -X POST "http://localhost:8000/api/v1/task/reasoning" \
  -H "Content-Type: application/json" \
  -d '{"prompt": "分析AI技术的未来发展方向"}'

# 组成任务
curl -X POST "http://localhost:8000/api/v1/task/composition" \
  -H "Content-Type: application/json" \
  -d '{"prompt": "写一篇科技博客文章", "parameters": {"style_guide": {"style": "专业"}, "target_length": 1000}}'
```

## 🎯 核心特性

### 三种基础任务类型

#### 🔍 检索代理 (SearchAgent)
- 信息收集和搜索
- 支持网页内容抓取
- AI驱动的搜索策略优化
- 结果去重和排序

#### 🧠 推理代理 (ReasoningAgent)
- 逻辑分析和推理
- 问题分解和解决
- 决策支持和规划
- 置信度评估

#### ✍️ 组成代理 (CompositionAgent)
- 内容生成和写作
- 多风格支持
- 结构化写作
- 质量评估和润色

### 工作流引擎

基于WBS工作分解结构的完整工作流：

1. **用户提示** - 接收写作需求
2. **任务图创建** - 分析需求并构建任务图
3. **递归任务分解** - 将复杂任务分解为子任务
4. **动态任务集成** - 并行执行和结果整合
5. **自适应规划** - 基于反馈调整策略
6. **内容生成** - 输出最终结果

### 双模型支持

- **Gemini 2.0 Flash**: 主要用于推理和分析任务
- **OpenRouter**: 支持多种模型，用于内容生成和回退

## 📚 API文档

### 主要端点

#### 写作接口
- `POST /api/v1/write` - 创建写作任务
- `GET /api/v1/workflow/{workflow_id}/status` - 获取工作流状态
- `DELETE /api/v1/workflow/{workflow_id}` - 取消工作流

#### 任务接口
- `POST /api/v1/task/{task_type}` - 执行单个任务
  - `task_type`: `search`, `reasoning`, `composition`

#### 系统接口
- `GET /api/v1/health` - 健康检查
- `GET /api/v1/models` - 获取可用模型
- `POST /api/v1/test/{component}` - 测试组件

## 🔧 配置说明

### 环境变量

```bash
# 必需 (至少设置一个)
GEMINI_API_KEY=your_gemini_api_key
OPENROUTER_API_KEY=your_openrouter_api_key

# 可选
OPENROUTER_BASE_URL=https://openrouter.ai/api/v1
DEFAULT_MODEL=anthropic/claude-3-haiku
```

### 依赖包

- `fastapi` - Web框架
- `uvicorn` - ASGI服务器
- `langchain` - LLM应用框架
- `google-generativeai` - Gemini API
- `httpx` - HTTP客户端
- `networkx` - 图数据结构

## 🧪 测试

### 运行测试

```bash
# 测试模型连接
curl -X POST "http://localhost:8000/api/v1/test/models"

# 测试代理功能
curl -X POST "http://localhost:8000/api/v1/test/agents"

# 测试完整工作流
curl -X POST "http://localhost:8000/api/v1/test/workflow"
```

### 开发模式

```bash
# 启用重载模式
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

## 📊 性能监控

系统提供内置的性能监控：

- 任务执行时间统计
- Token使用量追踪
- 工作流状态监控
- 错误率和成功率统计

## 🔒 安全说明

- API密钥通过环境变量配置
- 支持CORS配置
- 请求频率限制（可配置）
- 输入验证和清理

## 🤝 贡献

欢迎提交Issue和Pull Request来改进系统功能。

## 📄 许可证

本项目遵循开源协议。

---

**WriteHERE** | **AI赋能写作** | **递归 · 动态 · 智能**
