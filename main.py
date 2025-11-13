#!/usr/bin/env python3
"""
WriteHERE - AI写作助手主应用
基于WriteHERE架构的简化版实现
"""

import os
import sys
import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv

# 加载环境变量（确保从当前文件所在目录加载）
from pathlib import Path
_env_path = Path(__file__).resolve().parent / ".env"
load_dotenv(dotenv_path=str(_env_path), override=False)

# 添加当前目录到Python路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from api.routes import router

def create_app() -> FastAPI:
    """创建FastAPI应用"""

    app = FastAPI(
        title="WriteHERE",
        description="基于WriteHERE架构的AI写作助手",
        version="1.0.0",
        docs_url="/docs",
        redoc_url="/redoc"
    )

    # 配置CORS
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],  # 在生产环境中应该设置具体的域名
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # 注册路由
    app.include_router(router, prefix="/api/v1")

    # 根路径
    @app.get("/")
    async def root():
        return {
            "service": "WriteHERE",
            "version": "1.0.0",
            "description": "基于WriteHERE架构的AI写作助手",
            "docs": "/docs"
        }

    return app

app = create_app()

def main():
    """主函数"""
    # 检查环境变量
    check_environment()

    # 启动服务器
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )

def check_environment():
    """检查环境变量"""
    print("🚀 WriteHERE - AI写作助手")
    print("=" * 40)

    # 检查必需的环境变量
    required_vars = []
    optional_vars = ["GEMINI_API_KEY", "OPENROUTER_API_KEY"]

    missing_required = []
    for var in required_vars:
        if not os.getenv(var):
            missing_required.append(var)

    if missing_required:
        print("❌ 缺少必需的环境变量:")
        for var in missing_required:
            print(f"   - {var}")
        print("\n请设置环境变量后重试")
        exit(1)

    # 检查可选的环境变量
    available_providers = []
    for var in optional_vars:
        if os.getenv(var):
            if var == "GEMINI_API_KEY":
                available_providers.append("Gemini 2.0 Flash")
            elif var == "OPENROUTER_API_KEY":
                available_providers.append("OpenRouter")
        else:
            if var == "GEMINI_API_KEY":
                print("⚠️  GEMINI_API_KEY未设置，将使用模拟模式")
            elif var == "OPENROUTER_API_KEY":
                print("⚠️  OPENROUTER_API_KEY未设置，OpenRouter功能将不可用")

    if available_providers:
        print("✅ 可用模型提供商:")
        for provider in available_providers:
            print(f"   - {provider}")
    else:
        print("⚠️  没有配置任何模型提供商，将使用模拟模式")

    print("\n📖 API文档: http://localhost:8000/docs")
    print("🔗 ReDoc文档: http://localhost:8000/redoc")
    print("🏥 健康检查: http://localhost:8000/api/v1/health")
    print("=" * 40)

if __name__ == "__main__":
    main()
