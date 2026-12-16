<template>
  <div>
    <div class="page-header">
      <div>
        <h2>学习计划</h2>
        <div class="sub">长期规划 → 阶段 → 月 / 周计划 → 日任务，当前阶段自动高亮</div>
      </div>
      <el-button @click="load">刷新</el-button>
    </div>

    <el-card header="🧭 全年阶段时间轴">
      <el-timeline>
        <el-timeline-item
          v-for="p in phases"
          :key="p.id"
          :timestamp="`${p.start_date} → ${p.end_date}`"
          :color="p.id===currentId ? '#3b5bdb' : (p.end_date < today ? '#909399' : '#0f9b8e')"
          :type="p.id===currentId ? 'primary' : ''"
        >
          <div style="display:flex;align-items:center;gap:8px">
            <b style="font-size:15px">{{ p.name }}</b>
            <span v-if="p.id===currentId" class="tag now">当前所在</span>
            <span v-else-if="p.end_date < today" class="tag">已结束</span>
          </div>
          <div style="color:var(--muted);font-size:13px;margin:5px 0">🎯 {{ p.goal }}</div>
          <el-collapse>
            <el-collapse-item title="查看完整阶段内容">
              <div style="line-height:1.9;font-size:13px">
                <p><b>学习重点：</b>{{ p.study_method }}</p>
                <p><b>知识点范围：</b>{{ (p.knowledge_scope||[]).join('、') || '—' }}</p>
                <p><b>推荐资料：</b>{{ (p.recommended_resources||[]).join('、') || '—' }}</p>
                <p><b>每周安排：</b>{{ JSON.stringify(p.weekly_schedule||{}) }}</p>
                <p><b>阶段测试：</b>{{ p.test_plan || '—' }}</p>
                <p><b>验收标准：</b>{{ p.acceptance_criteria || '—' }}</p>
                <p class="note warn" style="margin:6px 0"><b>风险与调整：</b>{{ p.risk_strategy }}</p>
              </div>
            </el-collapse-item>
          </el-collapse>
        </el-timeline-item>
      </el-timeline>
    </el-card>

    <el-card header="📅 备考档案" style="margin-top:16px">
      <el-descriptions :column="3" border v-if="profile">
        <el-descriptions-item label="目标地区">{{ profile.region }}</el-descriptions-item>
        <el-descriptions-item label="专业">{{ profile.major_name }}（{{ profile.major_category }}）</el-descriptions-item>
        <el-descriptions-item label="学历">{{ profile.education }}</el-descriptions-item>
        <el-descriptions-item label="工作日学习">{{ profile.weekday_hours }} 小时</el-descriptions-item>
        <el-descriptions-item label="周末学习">{{ profile.weekend_hours }} 小时</el-descriptions-item>
        <el-descriptions-item label="每周目标">{{ profile.weekly_target_hours }} 小时</el-descriptions-item>
        <el-descriptions-item label="资料预算">¥{{ profile.budget_min }}–{{ profile.budget_max }}</el-descriptions-item>
        <el-descriptions-item label="备考周期">{{ profile.plan_start }} → {{ profile.plan_end }}</el-descriptions-item>
        <el-descriptions-item label="基础">{{ profile.experience_level }}</el-descriptions-item>
      </el-descriptions>
      <div class="note">基层工作经历认定以官方为准；可在「系统设置」补充工作起止、社保等材料信息。</div>
    </el-card>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { api } from '../api'

const phases = ref<any[]>([])
const profile = ref<any>(null)
const currentId = ref(0)
const today = new Date().toISOString().slice(0, 10)

async function load() {
  phases.value = await api.plan.phases()
  profile.value = await api.profile.get()
  try { const p: any = await api.plan.currentPhase(); currentId.value = p?.id || 0 } catch { currentId.value = 0 }
}
onMounted(load)
</script>
