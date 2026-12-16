# 数据库设计说明（Phase 1）

SQLite + SQLAlchemy 2.0，WAL 模式，外键强制。数据库文件 `backend/data/beikao.db`。

## 实体清单（15 张表，与 PRD 第十章对应）

| 表 | 实体 | 用途 |
|---|---|---|
| user_profile | UserProfile | 个人备考档案（含工作/社保/基层经历材料字段） |
| exam_target | ExamTarget | 考试目标（优先级/预估日期/官方链接） |
| study_phase | StudyPhase | 备考阶段（目标/知识点范围/方法/验收/风险） |
| study_plan | StudyPlan | 月/周计划（含 version 版本号） |
| study_task | StudyTask | 日任务（tag 支持补强/追赶，is_dynamic 标记 AI 注入） |
| study_record | StudyRecord | 实际学习记录（minutes+seconds 精确到秒，weak_points） |
| subject | Subject | 12 个考试科目 |
| knowledge_point | KnowledgePoint | 知识点（status/mastery/accuracy/复习次数） |
| mastery_record | MasteryRecord | 掌握度变更历史（before/after/evidence 可追溯） |
| mistake | Mistake | 错题（错因/正确思路/重复犯错/间隔复习阶段） |
| review_task | ReviewTask | 复习任务（due_date/stage/result） |
| course_material | CourseMaterial | 课程资料（价格/进度/需更新） |
| ai_conversation | AIConversation | AI 对话（含上下文预览/工具调用记录） |
| ai_plan_proposal | AIPlanProposal | 计划调整提案（before/after/status，需用户确认） |
| ai_plan_change_log | AIPlanChangeLog | 变更历史（可撤销 is_reverted） |
| backup_record | BackupRecord | 备份记录（SHA256/表行数/状态） |
| system_config | SystemConfig | 系统配置 |

## 关键设计决策

1. **掌握度不靠勾选**：`compute_mastery` = 练习正确率×0.6 + 复习次数×0.25 + 时间新鲜度×0.15，每次练习写入 MasteryRecord 留痕。
2. **自适应复习间隔**：1/2/4/7/15/30 天阶梯；答对进一阶，答错退一阶并累加 repeat_count。
3. **AI 不直接写库**：AI 只能通过 `app/ai/tools.py` 注册的 6 个只读工具访问数据；调整以 AIPlanProposal 提案形式呈现，用户确认后由后端业务接口写入并记录变更，支持撤销。
4. **计划不无限累积**：`planner.propose_adjustment` 检测本周执行率 <60% 时，把次日任务降级为半量「追赶」，而非堆叠。
5. **可追溯**：考试日期均带 `date_is_estimate` 标记；基层经历 `grassroots_verified` 默认「待核实」，系统不自行认定资格。

## 迁移

开发期用 `init_db()` 直接建表；生产用 Alembic（`backend/alembic/` 已初始化骨架）。备份恢复到 SQLite 时按外键依赖顺序清空再插入，且恢复前强制创建快照。
