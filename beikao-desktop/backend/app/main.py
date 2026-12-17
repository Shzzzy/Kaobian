"""FastAPI 本地业务服务入口。仅监听 127.0.0.1，供桌面壳与前端调用。"""
from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import settings
from app.core.seed import run_seed
from app.api import profile, plan, records, knowledge, review, resources, ai, backup, coach, recruitment, onboarding, assistant


@asynccontextmanager
async def lifespan(app: FastAPI):
    run_seed()
    yield


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="个人本地化备考学习管理工具 · 业务接口",
    lifespan=lifespan,
)

# 仅允许本机来源（Tauri 自定义协议与开发服务器）
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173", "tauri://localhost", "null"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(profile.router)
app.include_router(plan.router)
app.include_router(records.router)
app.include_router(knowledge.router)
app.include_router(review.router)
app.include_router(resources.router)
app.include_router(ai.router)
app.include_router(coach.router)
app.include_router(backup.router)
app.include_router(recruitment.router)
app.include_router(onboarding.router)
app.include_router(assistant.router)


@app.get("/")
def root():
    return {"app": settings.APP_NAME, "version": settings.APP_VERSION,
            "docs": "/docs", "status": "ok"}


@app.get("/health")
def health():
    return {"status": "ok"}
