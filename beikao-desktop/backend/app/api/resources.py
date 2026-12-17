"""课程与资料管理接口。"""
from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session
from fastapi import APIRouter, Depends, HTTPException

from app.core.database import get_db
from app.models import CourseMaterial
from app.schemas import MaterialIn, MaterialOut

router = APIRouter(prefix="/resources", tags=["资料"])

# 经过核对的公开知识入口。第三方平台只给主页和检索方向，不编造具体课程。
KNOWLEDGE_LINKS = [
    {"name": "国家公务员局 · 考试大纲与公告", "url": "https://www.scs.gov.cn/", "provider": "国家公务员局", "kind": "官方大纲", "subjects": ["资料分析", "判断推理", "言语理解", "数量关系", "常识判断", "申论小题", "申论大作文"], "description": "国考考试大纲、报考指南和官方招考政策。", "search_hint": "查看年度考试大纲中的能力要求和题型说明"},
    {"name": "中央机关公务员录用专题", "url": "http://bm.scs.gov.cn/pp/gkweb/core/web/ui/business/home/gkhome.html", "provider": "国家公务员局", "kind": "官方招考", "subjects": ["资料分析", "判断推理", "言语理解", "数量关系", "常识判断", "申论小题", "申论大作文"], "description": "国考专题、考试大纲、公告与官方附件。", "search_hint": "在考试大纲和招考公告中查找当年要求"},
    {"name": "福建省公务员考试录用网", "url": "https://gwykl.fujian.gov.cn/Portal/", "provider": "福建省公务员主管部门", "kind": "官方招考", "subjects": ["资料分析", "判断推理", "言语理解", "数量关系", "常识判断", "申论小题", "申论大作文", "公基(法律)", "公基(政治)", "公基(经济)", "时政", "省情"], "description": "福建省考公告、考试大纲、报考指南和政策问答。", "search_hint": "先确认当年福建省考大纲和申论要求"},
    {"name": "福建省人事考试网", "url": "https://www.fjpta.com/portal/", "provider": "福建省人事考试中心", "kind": "官方考试", "subjects": ["资料分析", "判断推理", "言语理解", "数量关系", "常识判断", "公基(法律)", "公基(政治)", "公基(经济)", "时政", "省情"], "description": "福建各类人事考试通知、考试计划和政策说明。", "search_hint": "查看事业单位考试科目和最新通知"},
    {"name": "国家法律法规数据库", "url": "https://flk.npc.gov.cn/", "provider": "全国人大", "kind": "权威知识", "subjects": ["公基(法律)", "常识判断"], "description": "查询现行有效的法律、行政法规和司法解释。", "search_hint": "按宪法、行政法、民法等主题查现行有效条文"},
    {"name": "中国政府网 · 政策", "url": "https://www.gov.cn/zhengce/", "provider": "中国政府网", "kind": "时政政策", "subjects": ["时政", "公基(政治)", "申论小题", "申论大作文"], "description": "国务院政策文件、政策解读和重要会议信息。", "search_hint": "按年度查看政策文件和官方解读"},
    {"name": "学习强国", "url": "https://www.xuexi.cn/", "provider": "学习强国", "kind": "时政学习", "subjects": ["时政", "公基(政治)", "常识判断", "申论小题", "申论大作文"], "description": "官方时政、理论文章、政策解读和公开视频。", "search_hint": "按考试时间范围积累时政和官方表述"},
    {"name": "国家智慧教育公共服务平台", "url": "https://www.smartedu.cn/", "provider": "教育部", "kind": "公开课程", "subjects": ["资料分析", "判断推理", "言语理解", "数量关系", "常识判断", "申论小题", "申论大作文"], "description": "公益公开课程和基础教育、职业与高等教育学习资源。", "search_hint": "可检索统计学基础、逻辑学、应用文写作等基础课程"},
    {"name": "中国大学 MOOC", "url": "https://www.icourse163.org/", "provider": "中国大学 MOOC", "kind": "公开课程", "subjects": ["资料分析", "判断推理", "言语理解", "数量关系", "申论小题", "申论大作文"], "description": "高校公开课程，可用于打牢统计、逻辑、语言和写作基础。", "search_hint": "搜索统计学基础、逻辑学、应用写作；报名前确认适用性"},
    {"name": "国家统计局 · 统计数据", "url": "https://www.stats.gov.cn/sj/ndsj/", "provider": "国家统计局", "kind": "数据知识", "subjects": ["资料分析", "常识判断"], "description": "统计年鉴和公开统计数据，用于理解资料分析常见指标。", "search_hint": "了解同比、环比、比重、平均数等指标的含义"},
    {"name": "福建省人民政府", "url": "https://www.fujian.gov.cn/", "provider": "福建省人民政府", "kind": "省情时政", "subjects": ["省情", "时政", "申论小题", "申论大作文"], "description": "福建省政府工作报告、政策文件和省情信息。", "search_hint": "查看福建省政府工作报告和年度重点工作"},
    {"name": "厦门市人民政府", "url": "https://www.xm.gov.cn/", "provider": "厦门市人民政府", "kind": "地方信息", "subjects": ["省情", "时政"], "description": "厦门市政府公开政策、工作报告和城市信息。", "search_hint": "查看厦门市政府工作报告和公开招聘相关政策"},
    {"name": "粉笔", "url": "https://www.fenbi.com/", "provider": "粉笔", "kind": "商业课程", "subjects": ["资料分析", "判断推理", "言语理解", "数量关系", "常识判断", "申论小题", "申论大作文", "公基(法律)", "公基(政治)", "公基(经济)", "时政", "省情"], "description": "公考和事业单位题库、系统课程、模考与教辅。免费内容和正版付费课程均需核对适用考试。", "search_hint": "按目标考试查看课程大纲、更新时间、配套讲义和试听内容"},
    {"name": "华图在线", "url": "https://v.huatu.com/", "provider": "华图教育", "kind": "商业课程", "subjects": ["资料分析", "判断推理", "言语理解", "数量关系", "常识判断", "申论小题", "申论大作文", "公基(法律)", "公基(政治)", "公基(经济)", "时政", "省情"], "description": "公职考试网课与配套学习服务，购买前应确认考试类型、师资、课时和有效期。", "search_hint": "先试听并对照当年考试大纲，不购买与目标考试无关的套餐"},
    {"name": "中公教育", "url": "https://www.offcn.com/", "provider": "中公教育", "kind": "商业教辅", "subjects": ["资料分析", "判断推理", "言语理解", "数量关系", "常识判断", "申论小题", "申论大作文", "公基(法律)", "公基(政治)", "公基(经济)", "时政", "省情"], "description": "考试资讯、图书教材、课程与题库。不同年份和地区版本必须区分。", "search_hint": "核对教材版次、适用地区、出版时间和配套题本"},
    {"name": "人民网", "url": "https://www.people.com.cn/", "provider": "人民网", "kind": "时政媒体", "subjects": ["时政", "公基(政治)", "常识判断", "申论小题", "申论大作文"], "description": "权威新闻报道、评论和理论文章，适合积累规范表达和政策背景。", "search_hint": "按考试覆盖时间范围整理重要会议、政策原文与权威解读"},
    {"name": "哔哩哔哩", "url": "https://www.bilibili.com/", "provider": "哔哩哔哩", "kind": "公开视频", "subjects": ["资料分析", "判断推理", "言语理解", "数量关系", "常识判断", "申论小题", "申论大作文", "公基(法律)", "公基(政治)", "公基(经济)", "时政", "省情"], "description": "存在大量公开学习视频，但质量、时效和作者身份差异较大，只作为补充学习渠道。", "search_hint": "搜索具体题型或知识点后，核对作者、发布时间、大纲年份和是否为完整体系课"},
    {"name": "闲鱼", "url": "https://www.goofish.com/", "provider": "闲鱼", "kind": "二手教材", "subjects": ["资料分析", "判断推理", "言语理解", "数量关系", "常识判断", "申论小题", "申论大作文", "公基(法律)", "公基(政治)", "公基(经济)", "时政", "省情"], "description": "可以寻找二手纸质教材、实体书和明确允许转让的正版资料；不推荐共享账号、盗录课程或盗版讲义。", "search_hint": "交易前核对 ISBN、出版时间、版次、缺页情况；时效性强的讲义不要只看低价"},
]


@router.get("/knowledge-links")
def knowledge_links(subject: str = ""):
    """返回当前科目可以去哪里学习和获取知识，不给不存在的下载地址。"""
    rows = [item for item in KNOWLEDGE_LINKS if not subject or subject in item["subjects"]]

    def metadata(item: dict) -> dict:
        kind = item["kind"]
        if kind in {"官方大纲", "官方招考", "官方考试", "官方地方"}:
            reliability, reliability_label, cost_label, cost_rank = "official", "官方", "免费", 0
        elif kind in {"权威知识", "时政政策", "时政学习", "时政媒体", "地方信息", "省情时政"}:
            reliability, reliability_label, cost_label, cost_rank = "authoritative", "权威", "免费", 0
        elif kind in {"公开课程", "公开视频", "数据知识"}:
            reliability, reliability_label, cost_label, cost_rank = "public", "公开学习", "免费为主", 1
        elif kind in {"商业课程", "商业教辅"}:
            reliability, reliability_label, cost_label, cost_rank = "commercial", "商业平台", "部分免费/付费", 2
        else:
            reliability, reliability_label, cost_label, cost_rank = "community", "二手/社区", "按商品", 3
        return {
            **item,
            "reliability": reliability,
            "reliability_label": reliability_label,
            "cost_label": cost_label,
            "is_free": cost_rank == 0,
            "last_verified": "2026-12-17",
            "refresh_policy": "每次进入或点击刷新时重新读取来源库",
            "_rank": (cost_rank, {"official": 0, "authoritative": 1, "public": 2, "commercial": 3, "community": 4}[reliability]),
        }

    result = sorted((metadata(item) for item in rows), key=lambda item: item["_rank"])
    for item in result:
        item.pop("_rank", None)
    return result


@router.get("", response_model=list[MaterialOut])
def list_materials(db: Session = Depends(get_db)):
    return db.scalars(select(CourseMaterial).order_by(CourseMaterial.id)).all()


@router.post("", response_model=MaterialOut, status_code=201)
def create_material(payload: MaterialIn, db: Session = Depends(get_db)):
    m = CourseMaterial(**payload.model_dump())
    db.add(m)
    db.commit()
    db.refresh(m)
    return m


@router.patch("/{material_id}", response_model=MaterialOut)
def update_material(material_id: int, payload: dict, db: Session = Depends(get_db)):
    m = db.get(CourseMaterial, material_id)
    if not m:
        raise HTTPException(404, "资料不存在")
    for k, v in payload.items():
        if hasattr(m, k) and k not in {"id", "created_at", "updated_at"}:
            setattr(m, k, v)
    db.commit()
    db.refresh(m)
    return m


@router.delete("/{material_id}", status_code=204)
def delete_material(material_id: int, db: Session = Depends(get_db)):
    m = db.get(CourseMaterial, material_id)
    if not m:
        raise HTTPException(404, "资料不存在")
    db.delete(m)
    db.commit()
