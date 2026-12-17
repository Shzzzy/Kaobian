"""Pydantic v2 输入输出模型（请求校验 / 响应序列化）。"""
from __future__ import annotations

from datetime import date, datetime
from typing import Any
from pydantic import BaseModel, ConfigDict, Field


class ORMModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)


# ---------- 档案 ----------
class UserProfileIn(BaseModel):
    name: str = ""
    birth_date: date | None = None
    region: str = "厦门"
    education: str = "全日制本科"
    graduate_date: date | None = None
    major_name: str = ""
    major_code: str = ""
    major_category: str = ""
    political_status: str = "非中共党员"
    ethnicity: str = "汉族"
    work_state: str = "在职备考"
    work_units: list[dict] = Field(default_factory=list)
    has_social_security: bool = False
    grassroots_years_claim: float = 0
    grassroots_verified: str = "待核实"
    certificates: list[str] = Field(default_factory=list)
    weekday_hours: float = 1
    weekend_hours: float = 2
    weekly_target_hours: float = 9
    budget_min: float = 500
    budget_max: float = 1000
    plan_start: date | None = None
    plan_end: date | None = None
    experience_level: str = "零基础"
    notes: str = ""


class UserProfileOut(ORMModel):
    id: int
    name: str
    birth_date: date | None
    region: str
    education: str
    graduate_date: date | None
    major_name: str
    major_code: str
    major_category: str
    political_status: str
    ethnicity: str
    work_state: str
    work_units: list[dict]
    has_social_security: bool
    grassroots_years_claim: float
    grassroots_verified: str
    certificates: list[str]
    weekday_hours: float
    weekend_hours: float
    weekly_target_hours: float
    budget_min: float
    budget_max: float
    plan_start: date | None
    plan_end: date | None
    experience_level: str
    notes: str
    updated_at: datetime


class ExamTargetIn(BaseModel):
    name: str
    category: str
    priority: int = 2
    exam_date: date | None = None
    date_is_estimate: bool = True
    official_url: str = ""
    enabled: bool = True
    notes: str = ""


class ExamTargetOut(ORMModel):
    id: int
    name: str
    category: str
    priority: int
    exam_date: date | None
    date_is_estimate: bool
    official_url: str
    enabled: bool
    notes: str


# ---------- 计划与任务 ----------
class PhaseOut(ORMModel):
    id: int
    code: str
    name: str
    start_date: date
    end_date: date
    goal: str
    knowledge_scope: list
    study_method: str
    recommended_resources: list
    weekly_schedule: dict
    test_plan: str
    acceptance_criteria: str
    risk_strategy: str
    sort_order: int


class PhaseIn(BaseModel):
    code: str
    name: str
    start_date: date
    end_date: date
    goal: str = ""
    knowledge_scope: list = Field(default_factory=list)
    study_method: str = ""
    recommended_resources: list = Field(default_factory=list)
    weekly_schedule: dict = Field(default_factory=dict)
    test_plan: str = ""
    acceptance_criteria: str = ""
    risk_strategy: str = ""
    sort_order: int = 0


class PlanIn(BaseModel):
    phase_id: int | None = None
    title: str
    period: str = ""
    start_date: date | None = None
    end_date: date | None = None
    goal: str = ""
    status: str = "active"


class PlanOut(ORMModel):
    id: int
    phase_id: int | None
    title: str
    period: str
    start_date: date | None
    end_date: date | None
    goal: str
    status: str
    source: str
    version: int


class TaskIn(BaseModel):
    plan_id: int | None = None
    task_date: date
    title: str
    module: str = ""
    knowledge_point_ids: list[int] = Field(default_factory=list)
    planned_minutes: int = 60
    sort_order: int = 0
    status: str = "todo"
    tag: str = "normal"
    note: str = ""


class TaskOut(ORMModel):
    id: int
    plan_id: int | None
    task_date: date
    title: str
    module: str
    knowledge_point_ids: list
    planned_minutes: int
    sort_order: int
    status: str
    tag: str
    is_dynamic: bool
    note: str
    completed_at: datetime | None


class TaskPatch(BaseModel):
    title: str | None = None
    module: str | None = None
    planned_minutes: int | None = None
    status: str | None = None
    sort_order: int | None = None
    tag: str | None = None
    note: str | None = None


# ---------- 学习记录 ----------
class RecordIn(BaseModel):
    task_id: int | None = None
    study_date: date
    minutes: int = 0
    seconds: int = 0
    module: str = ""
    source: str = "stopwatch"
    content: str = ""
    problems: str = ""
    result: str = ""
    exercises: int = 0
    correct: int = 0
    weak_points: list[str] = Field(default_factory=list)


class RecordOut(ORMModel):
    id: int
    task_id: int | None
    study_date: date
    started_at: datetime | None
    minutes: int
    seconds: int
    module: str
    source: str
    content: str
    problems: str
    result: str
    exercises: int
    correct: int
    weak_points: list
    created_at: datetime


# ---------- 知识点 ----------
class SubjectOut(ORMModel):
    id: int
    name: str
    category: str
    sort_order: int


class KnowledgePointIn(BaseModel):
    subject_id: int
    name: str
    status: str = "未学习"
    resource_ids: list[int] = Field(default_factory=list)
    note: str = ""


class KnowledgePointOut(ORMModel):
    id: int
    subject_id: int
    name: str
    status: str
    accuracy: float
    review_count: int
    mastery: float
    last_test_date: date | None
    last_error_reason: str
    ai_evaluation: str


class MasteryUpdate(BaseModel):
    point_id: int
    evidence: str
    exercises: int = 0
    correct: int = 0
    note: str = ""


# ---------- 错题与复习 ----------
class MistakeIn(BaseModel):
    created_date: date
    subject: str = ""
    module: str = ""
    knowledge_point_ids: list[int] = Field(default_factory=list)
    stem: str = ""
    options: str = ""
    correct_answer: str = ""
    user_answer: str = ""
    error_reason: str = ""
    right_thinking: str = ""
    resource_ids: list[int] = Field(default_factory=list)


class MistakeOut(ORMModel):
    id: int
    created_date: date
    subject: str
    module: str
    knowledge_point_ids: list
    stem: str
    options: str
    correct_answer: str
    user_answer: str
    error_reason: str
    right_thinking: str
    repeat_count: int
    next_review_date: date | None
    last_review_date: date | None
    mastered: bool
    ai_analysis: str
    review_stage: int


class ReviewResultIn(BaseModel):
    mistake_id: int
    result: str  # pass / fail
    note: str = ""


# ---------- 资料 ----------
class MaterialIn(BaseModel):
    name: str
    material_type: str = "课程"
    exam_category: str = ""
    subject: str = ""
    knowledge_points: list[int] = Field(default_factory=list)
    source: str = ""
    version: str = ""
    year: int | None = None
    price: float = 0
    is_studied: bool = False
    progress: float = 0
    rating: int | None = None
    need_update: bool = False
    purchase_date: date | None = None
    note: str = ""
    access_type: str = ""
    access_url: str = ""
    acquisition_note: str = ""
    applicable_exam: str = ""
    validity_status: str = "unverified"
    verified_at: date | None = None


class MaterialOut(ORMModel):
    id: int
    name: str
    material_type: str
    exam_category: str
    subject: str
    knowledge_points: list
    source: str
    version: str
    year: int | None
    price: float
    is_studied: bool
    progress: float
    rating: int | None
    need_update: bool
    purchase_date: date | None
    note: str
    access_type: str = ""
    access_url: str = ""
    acquisition_note: str = ""
    applicable_exam: str = ""
    validity_status: str = "unverified"
    verified_at: date | None = None


# ---------- AI ----------
class ChatIn(BaseModel):
    message: str
    context_days: int = 14


class ProposalOut(ORMModel):
    id: int
    title: str
    reason: str
    referenced_data: dict
    before: dict
    after: dict
    status: str
    confirmed_at: datetime | None


class AISettingsIn(BaseModel):
    base_url: str
    model: str
    api_key: str
    temperature: float = 0.3
    timeout: int = 60
    context_mask_enabled: bool = True


class AISettingsOut(BaseModel):
    base_url: str
    model: str
    api_key_masked: str
    temperature: float
    timeout: int
    context_mask_enabled: bool
    configured: bool
