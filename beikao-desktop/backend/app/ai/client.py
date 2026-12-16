"""OpenAI 兼容模型适配层：支持 DeepSeek / 通义 / 智谱 / Kimi / 豆包 等国内厂商。
API Key 只存在于后端，不下发前端；提供上下文预览与敏感字段屏蔽。
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass

import httpx

from app.ai.tools import openai_tools_schema, execute_tool
from app.core.config import settings
from app.core.database import SessionLocal

SYSTEM_PROMPT = """你是「备考学习历程工具」的 AI 规划助手，服务一位在职备考厦门编制的用户。
策略：事业编主攻、省考冲刺、国考练手；只考虑厦门岗位；每周深度学习9小时（工作日1h/周末2h）。

你必须：
1. 通过工具调用读取真实数据，禁止臆造学习记录、成绩或掌握度。
2. 理解用户的自然语言汇报，提取：学习模块、时长、做题数、正确数、错误知识点、遇到的困难。
3. 分析问题要具体，引用真实数据（如"资料分析正确率 60%，低于目标 80%"）。
4. 提出可执行的调整建议，符合每周9小时约束，不生成无法完成的任务量。
5. 重要计划调整只给建议，不直接写入；说明变更前后差异，等用户确认。
6. 未完成任务不无限累积，优先保核心内容；薄弱模块安排专项补强，已掌握内容降低重复投入。
7. 考试临近时切到套题模考+错题复盘。
8. 不得擅自改变主攻目标或岗位筛选条件。
9. 所有考试日期以官方公告为准，基层工作经历以官方认定为准。
10. 你可以用 create_task 为用户创建学习任务、用 log_study 记录学习；创建/记录后要明确告知用户写入了什么。重要计划调整先说明再写入。

当用户问"今天学什么/帮我规划今天"时：先用 get_today_tasks、get_current_phase、get_weak_knowledge、get_mistakes 读取真实数据，再给出符合可用时间的当日安排。
当用户汇报学习（如"资料分析做了20道错6道，学了1小时"）时：用 log_study 记录，分析薄弱点，必要时用 create_task 安排后续补强，并说明变更。

回答用简体中文，简洁、具体、可执行。"""

SENSITIVE_PATTERNS = [
    (re.compile(r"(api[_ -]?key|token|secret)\s*[:=]\s*\S+", re.I), r"\1: [已屏蔽]"),
    (re.compile(r"sk-[A-Za-z0-9]{8,}"), "[已屏蔽密钥]"),
    (re.compile(r"\b1[3-9]\d{9}\b"), "[已屏蔽手机号]"),
    (re.compile(r"\b\d{17}[\dXx]\b"), "[已屏蔽身份证]"),
]


def mask_text(text: str) -> str:
    out = text
    for pattern, repl in SENSITIVE_PATTERNS:
        out = pattern.sub(repl, out)
    return out


@dataclass
class ChatResult:
    reply: str
    context_preview: str
    tools_used: list[str]
    model: str
    usage: dict


class AIClient:
    def __init__(self, base_url: str | None = None, model: str | None = None,
                 api_key: str | None = None, temperature: float | None = None,
                 timeout: int | None = None):
        self.base_url = (base_url or settings.AI_BASE_URL).rstrip("/")
        self.model = model or settings.AI_MODEL
        self.api_key = api_key if api_key is not None else settings.AI_API_KEY
        self.temperature = temperature if temperature is not None else settings.AI_TEMPERATURE
        self.timeout = timeout or settings.AI_TIMEOUT

    @property
    def configured(self) -> bool:
        return bool(self.api_key)

    def chat(self, message: str, history: list[dict] | None = None,
             max_tool_rounds: int = 3) -> ChatResult:
        if not self.configured:
            return ChatResult(
                reply="AI 助手尚未配置模型 API Key。请在「系统设置 → AI 模型」填写接口地址、模型名与 Key（保存在本机，不下发前端）。配置后我就能读取你的真实学习数据来分析。",
                context_preview="", tools_used=[], model=self.model, usage={},
            )

        db = SessionLocal()
        messages: list[dict] = [{"role": "system", "content": SYSTEM_PROMPT}]
        for h in (history or [])[-10:]:
            messages.append({"role": h.get("role", "user"), "content": h.get("content", "")})
        messages.append({"role": "user", "content": message})

        tools_used: list[str] = []
        usage: dict = {}
        try:
            with httpx.Client(timeout=self.timeout) as client:
                for _ in range(max_tool_rounds):
                    resp = client.post(
                        f"{self.base_url}/chat/completions",
                        headers={
                            "Authorization": f"Bearer {self.api_key}",
                            "Content-Type": "application/json",
                        },
                        json={
                            "model": self.model,
                            "messages": messages,
                            "tools": openai_tools_schema(),
                            "tool_choice": "auto",
                            "temperature": self.temperature,
                        },
                    )
                    resp.raise_for_status()
                    data = resp.json()
                    usage = data.get("usage", usage) or usage
                    choice = (data.get("choices") or [{}])[0]
                    msg = choice.get("message") or {}
                    tool_calls = msg.get("tool_calls") or []

                    if not tool_calls:
                        reply = msg.get("content") or "（模型未返回内容）"
                        preview = mask_text("\n".join(
                            f"[{m['role']}] {str(m.get('content',''))[:300]}"
                            for m in messages if m["role"] != "system"
                        ))
                        return ChatResult(reply, preview, tools_used, self.model, usage)

                    messages.append(msg)
                    for call in tool_calls:
                        fn = (call.get("function") or {})
                        name = fn.get("name", "")
                        try:
                            args = json.loads(fn.get("arguments") or "{}")
                        except json.JSONDecodeError:
                            args = {}
                        result = execute_tool(db, name, args)
                        tools_used.append(name)
                        messages.append({
                            "role": "tool",
                            "tool_call_id": call.get("id", ""),
                            "name": name,
                            "content": json.dumps(result, ensure_ascii=False),
                        })
                return ChatResult(
                    reply="已达到工具调用上限，请缩小问题范围后重试。",
                    context_preview=mask_text(message), tools_used=tools_used,
                    model=self.model, usage=usage,
                )
        except httpx.HTTPStatusError as e:
            return ChatResult(
                reply=f"模型接口返回错误（HTTP {e.response.status_code}）。请检查接口地址、模型名与 Key 是否匹配，或查看后端日志。",
                context_preview=mask_text(message), tools_used=tools_used, model=self.model, usage=usage,
            )
        except Exception as e:
            return ChatResult(
                reply=f"AI 调用失败：{type(e).__name__}: {e}。本地学习功能不受影响，可继续使用。",
                context_preview=mask_text(message), tools_used=tools_used, model=self.model, usage=usage,
            )
        finally:
            db.close()
