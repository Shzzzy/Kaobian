<template>
  <div>
    <div class="page-header">
      <div>
        <h2>每日任务与学习计时</h2>
        <div class="sub">按工作日 1h / 周末 2h 生成，可按今日实际调整；秒表计时结束自动写入学习记录</div>
      </div>
      <el-date-picker v-model="day" type="date" placeholder="选择日期" @change="load" />
    </div>

    <el-row :gutter="16">
      <el-col :span="15">
        <el-card>
          <template #header>
            <div style="display:flex;justify-content:space-between;align-items:center">
              <span>任务列表</span>
              <div>
                <el-button size="small" @click="generate(false)">预览生成</el-button>
                <el-button size="small" type="primary" @click="generate(true)">生成并保存</el-button>
                <el-button size="small" @click="addDialog">+ 新任务</el-button>
              </div>
            </div>
          </template>
          <div v-if="!tasks.length" style="color:var(--muted);padding:20px 0">暂无任务，点「生成并保存」按日期规则创建。</div>
          <div v-for="t in tasks" :key="t.id" :class="['task-item', t.status==='done'?'done':'']">
            <el-checkbox :model-value="t.status==='done'" @change="toggle(t)" />
            <div class="title">
              {{ t.title }}
              <span v-if="t.tag==='补强'" class="tag dyn">动态补强</span>
              <span v-else-if="t.tag==='追赶'" class="tag weak">追赶</span>
            </div>
            <div class="meta">{{ t.module || '综合' }} · {{ t.planned_minutes }}min · {{ t.status }}</div>
            <el-button size="small" link @click="startFor(t)">计时</el-button>
            <el-button size="small" link type="danger" @click="del(t)">删</el-button>
          </div>
        </el-card>

        <el-card header="最近学习记录" style="margin-top:16px">
          <el-table :data="records" size="small" max-height="280">
            <el-table-column prop="study_date" label="日期" width="110" />
            <el-table-column prop="module" label="模块" width="110" />
            <el-table-column label="时长" width="100">
              <template #default="{row}">{{ ((row.minutes||0) + (row.seconds||0)/60).toFixed(1) }} min</template>
            </el-table-column>
            <el-table-column prop="source" label="来源" width="100" />
            <el-table-column prop="content" label="内容" show-overflow-tooltip />
          </el-table>
        </el-card>
      </el-col>

      <el-col :span="9">
        <el-card header="⏱ 学习秒表">
          <div class="timer-display">{{ fmt(elapsed) }}</div>
          <div style="text-align:center;color:var(--muted);font-size:12px;margin-bottom:12px">
            {{ running ? '专注中 · 暂停不计入' : (elapsed>0 ? '已暂停' : '按下开始即视为学习') }}
            <span v-if="currentTask"> · {{ currentTask.title }}</span>
          </div>
          <div style="display:flex;gap:8px;justify-content:center;flex-wrap:wrap">
            <el-button type="primary" v-if="!running" @click="start">▶ 开始</el-button>
            <el-button v-else @click="pause">⏸ 暂停</el-button>
            <el-button :disabled="elapsed===0" @click="resume" v-if="!running && elapsed>0">▶ 继续</el-button>
            <el-button type="success" :disabled="elapsed===0" @click="finish">结束并记录</el-button>
            <el-button @click="reset">重置</el-button>
          </div>
          <div class="note" style="margin-top:14px">
            结束后本次时长（精确到秒）写入学习记录，任务自动标记完成，并计入本周统计。数据存本机，关闭页面会中断当前计时，已完成的记录会保留。
          </div>
        </el-card>
      </el-col>
    </el-row>

    <el-dialog v-model="showAdd" title="新增任务" width="480px">
      <el-form :model="form" label-width="90px">
        <el-form-item label="任务名称"><el-input v-model="form.title" /></el-form-item>
        <el-form-item label="模块"><el-input v-model="form.module" /></el-form-item>
        <el-form-item label="计划分钟"><el-input-number v-model="form.planned_minutes" :min="5" :max="480" /></el-form-item>
        <el-form-item label="标签">
          <el-select v-model="form.tag" style="width:100%">
            <el-option label="普通" value="normal" />
            <el-option label="动态补强" value="补强" />
            <el-option label="追赶" value="追赶" />
          </el-select>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="showAdd=false">取消</el-button>
        <el-button type="primary" @click="saveTask">保存</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted, onUnmounted } from 'vue'
import { api } from '../api'
import { ElMessage } from 'element-plus'

const day = ref(new Date().toISOString().slice(0, 10))
const tasks = ref<any[]>([])
const records = ref<any[]>([])
const showAdd = ref(false)
const form = ref({ title: '', module: '', planned_minutes: 60, tag: 'normal' })

// 秒表
const elapsed = ref(0)
const running = ref(false)
const currentTask = ref<any>(null)
let ticker: number | undefined
let baseElapsed = 0
let startedAt = 0

function fmt(sec: number) {
  const h = Math.floor(sec / 3600), m = Math.floor(sec % 3600 / 60), s = sec % 60
  return `${String(h).padStart(2,'0')}:${String(m).padStart(2,'0')}:${String(s).padStart(2,'0')}`
}
function start() {
  if (!elapsed.value) baseElapsed = 0
  startedAt = Date.now()
  running.value = true
  ticker = window.setInterval(() => {
    elapsed.value = baseElapsed + Math.floor((Date.now() - startedAt) / 1000)
  }, 250)
}
function pause() {
  if (ticker) clearInterval(ticker)
  baseElapsed = elapsed.value
  running.value = false
}
function resume() { start() }
function reset() {
  if (ticker) clearInterval(ticker)
  running.value = false; elapsed.value = 0; baseElapsed = 0
  currentTask.value = null
}
async function finish() {
  if (ticker) clearInterval(ticker)
  running.value = false
  const sec = elapsed.value
  await api.records.add({
    task_id: currentTask.value?.id || null,
    study_date: day.value,
    minutes: Math.floor(sec / 60),
    seconds: sec % 60,
    module: currentTask.value?.module || '',
    source: 'stopwatch',
    content: currentTask.value?.title || '自由学习',
  })
  ElMessage.success(`已记录 ${(sec/60).toFixed(1)} 分钟`)
  reset()
  await load()
}
function startFor(t: any) { currentTask.value = t; if (!running.value) start() }

async function load() {
  tasks.value = await api.plan.tasks({ start: day.value, end: day.value })
  records.value = await api.records.list({ limit: 30 })
}
async function generate(persist: boolean) {
  await api.plan.generate(day.value, persist)
  ElMessage.success(persist ? '已生成并保存任务' : '已预览（未保存，可点生成并保存写入）')
  await load()
}
async function toggle(t: any) {
  await api.plan.patchTask(t.id, { status: t.status === 'done' ? 'todo' : 'done' })
  await load()
}
async function del(t: any) { await api.plan.delTask(t.id); await load() }
function addDialog() { form.value = { title: '', module: '', planned_minutes: 60, tag: 'normal' }; showAdd.value = true }
async function saveTask() {
  await api.plan.addTask({ ...form.value, task_date: day.value })
  showAdd.value = false
  await load()
}
onMounted(load)
onUnmounted(() => { if (ticker) clearInterval(ticker) })
</script>
