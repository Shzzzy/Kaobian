<template>
  <div>
    <div class="page-header">
      <div>
        <h2>学习驾驶舱</h2>
        <div class="sub" v-if="data?.phase">当前阶段：<b>{{ data.phase.name }}</b> · {{ data.phase.goal }}</div>
      </div>
      <div style="display:flex;gap:8px">
        <el-button type="primary" @click="$router.push('/coach')">🤖 问教练：今天学什么</el-button>
        <el-button @click="$router.push('/tasks')">开始学习计时</el-button>
      </div>
    </div>

    <el-alert type="info" :closable="false" show-icon style="margin-bottom:16px">
      <template #title>
        直接汇报学习就能自动记录并规划后续：
        <b>「资料分析做了20道错6道，增长率不会，学了1.5小时」</b>
        → 教练会解析、记录、更新掌握度、安排补强。
        <el-link type="primary" @click="$router.push('/coach')" style="margin-left:6px">去问 AI 教练 →</el-link>
      </template>
    </el-alert>

    <div class="stat-grid" v-if="data">
      <div class="stat-card">
        <div class="label">今日任务进度</div>
        <div class="value">{{ data.task_progress.done }}<small> / {{ data.task_progress.total }} 项</small></div>
      </div>
      <div class="stat-card">
        <div class="label">本周累计学习</div>
        <div class="value">{{ (data.week_minutes/60).toFixed(1) }}<small> 小时</small></div>
      </div>
      <div class="stat-card">
        <div class="label">当前薄弱模块</div>
        <div class="value" style="font-size:17px">{{ data.weak_modules.length ? data.weak_modules.join('、') : '暂无' }}</div>
      </div>
      <div class="stat-card">
        <div class="label">待复习错题</div>
        <div class="value">{{ data.due_reviews.length }}<small> 道</small></div>
      </div>
    </div>

    <el-row :gutter="16">
      <el-col :span="14">
        <el-card header="📋 今日学习任务">
          <div v-if="!data?.tasks.length" style="color:var(--muted)">今日暂无任务，可到「每日任务」一键生成。</div>
          <div v-for="t in data?.tasks" :key="t.id" :class="['task-item', t.status==='done'?'done':'']">
            <el-checkbox :model-value="t.status==='done'" @change="toggle(t)" />
            <div class="title">
              {{ t.title }}
              <span v-if="t.tag==='补强'" class="tag dyn">动态补强</span>
              <span v-else-if="t.tag==='追赶'" class="tag weak">追赶</span>
            </div>
            <div class="meta">{{ t.module || '综合' }} · {{ t.planned_minutes }}min</div>
          </div>
        </el-card>
        <el-card header="⏭ 明日预告" style="margin-top:16px">
          <div v-if="!data?.tomorrow.length" style="color:var(--muted)">暂无明日任务</div>
          <div v-for="t in data?.tomorrow" :key="t.id" class="task-item">
            <div class="title">{{ t.title }}</div>
            <div class="meta">{{ moduleText(t) }} · {{ t.planned_minutes }}min</div>
          </div>
        </el-card>
      </el-col>
      <el-col :span="10">
        <el-card header="🎯 薄弱知识点">
          <div v-if="!data?.weak_points.length" style="color:var(--muted)">暂无标记为薄弱的知识点</div>
          <div v-for="p in data?.weak_points" :key="p.name" style="margin-bottom:10px">
            <div style="display:flex;justify-content:space-between;font-size:13px">
              <span>{{ p.name }}</span><span style="color:var(--red)">掌握度 {{ p.mastery }}</span>
            </div>
            <el-progress :percentage="Math.round(p.mastery)" :stroke-width="6" color="#d64545" />
          </div>
        </el-card>
        <el-card header="📌 待复习错题" style="margin-top:16px">
          <div v-if="!data?.due_reviews.length" style="color:var(--muted)">今日没有到期复习</div>
          <div v-for="m in data?.due_reviews" :key="m.id" style="font-size:13px;padding:6px 0;border-bottom:1px solid var(--line)">
            <span class="tag weak">{{ m.module }}</span> {{ m.stem }}
          </div>
          <el-button link type="primary" @click="$router.push('/review')" style="margin-top:10px">前往复习 →</el-button>
        </el-card>
      </el-col>
    </el-row>
    <div class="note">打开本页即可知道今天学什么、当前最需要解决的问题。完成任务勾选后自动计入进度；学习时长以「每日任务」页的秒表计时为准。</div>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { api } from '../api'
import { ElMessage } from 'element-plus'

const data = ref<any>(null)

async function load() { data.value = await api.plan.dashboard() }
function moduleText(t: any) { return t.module || '综合' }
async function toggle(t: any) {
  await api.plan.patchTask(t.id, { status: t.status === 'done' ? 'todo' : 'done' })
  ElMessage.success('已更新')
  await load()
}
onMounted(load)
</script>
