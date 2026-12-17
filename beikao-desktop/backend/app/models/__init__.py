"""第一阶段数据模型集合。"""
from app.models.base import TimestampMixin
from app.models.profile import UserProfile, ExamTarget
from app.models.plan import StudyPhase, StudyPlan, StudyTask, StudyRecord
from app.models.knowledge import Subject, KnowledgePoint, MasteryRecord
from app.models.review import Mistake, ReviewTask
from app.models.resource import CourseMaterial
from app.models.ai import AIConversation, AIPlanProposal, AIPlanChangeLog
from app.models.coach import CoachMessage
from app.models.system import BackupRecord, SystemConfig
from app.models.recruitment import RecruitmentPosition

__all__ = [
    "TimestampMixin",
    "UserProfile", "ExamTarget",
    "StudyPhase", "StudyPlan", "StudyTask", "StudyRecord",
    "Subject", "KnowledgePoint", "MasteryRecord",
    "Mistake", "ReviewTask",
    "CourseMaterial",
    "AIConversation", "AIPlanProposal", "AIPlanChangeLog",
    "CoachMessage",
    "BackupRecord", "SystemConfig",
    "RecruitmentPosition",
]
