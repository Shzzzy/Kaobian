<template>
  <div>
    <div class="page-header">
      <div>
        <h2>🤖 AI 教练</h2>
        <div class="sub">问我「今天学什么」「我的进度怎么样」，或直接汇报学习。我会读懂内容、自动记录并动态规划后续</div>
      </div>
      <el-tag :type="aiEnabled ? 'success' : 'info'" effect="dark">
        {{ aiEnabled ? '真 AI 已接入' : '本地智能引擎（无需配置）' }}
      </el-tag>
    </div>

    <el-row :gutter="16">
      <!-- 左：对话 -->
      <el-col :span="16">
        <el-card>
          <div class="chat-box" ref="chatBox">
            <div v-if="!messages.length" class="welcome">
              <div class="welcome-title">👋 我是你的备考教练</div>
              <div class="welcome-text">直接告诉我你今天学了什么，我会自动解析、记录、更新掌握度并安排后续补强。</div>
              <div class="welcome-eg">例如：<b>「资料分析做了20道错6道，增长率和比重不太会，判断推理太慢，学了1.5小时」</b></div>
              <div class="welcome-text" style="margin-top:8px">也可以问我：</div>
              <div class="welcome-chips">
                <span class="chip" @click="quickAsk('今天学什么')">今天学什么</span>
                <span class="chip" @click="quickAsk('我的进度怎么样')">我的进度怎么样</span>
                <span class="chip" @click="quickAsk('我的薄弱在哪')">我的薄弱在哪</span>
                <span class="chip" @click="quickAsk('现在该重点学什么')">现在该重点学什么</span>
              </div>
            </div>

            <div v-for="m in messages" :key="m.id" :class="['msg', m.role === 'user' ? 'me' : 'bot']">
              <div class="who">{{ m.role === 'user' ? '我' : '教练' }}</div>
              <div class="msg-body">
                <!-- 文本消息 -->
                <div v-if="m.kind === 'text'" class="bubble text-bubble">{{ m.content }}</div>

                <!-- 规划卡片 -->
                <div v-else-if="m.kind === 'plan'" class="card plan-card">
                  <div class="card-head">
                    <span class="card-title">📅 {{ m.payload.date }} 学习安排</span>
                    <el-tag size="small" effect="plain">{{ m.payload.phase || '当前阶段' }}</el-tag>
                  </div>
                  <div class="card-meta">
                    可用 {{ m.payload.available_hours }} 小时 · 共 {{ m.payload.total_minutes }} 分钟
                  </div>
                  <div class="plan-list">
                    <div v-for="(b, i) in m.payload.blocks" :key="i" class="plan-row">
                      <span class="plan-idx">{{ i + 1 }}</span>
                      <div class="plan-main">
                        <div class="plan-title">{{ b.title }}</div>
                        <div class="plan-sub">{{ b.module }}<template v-if="b.reason"> · {{ b.reason }}</template></div>
                      </div>
                      <el-tag v-if="b.tag === '补强'" size="small" type="warning">补强</el-tag>
                      <span class="plan-min">{{ b.minutes }} 分钟</span>
                    </div>
                  </div>
                  <div class="reason-box">
                    <div class="reason-title">为什么这样安排</div>
                    <div v-for="(r, i) in m.payload.reasons" :key="i" class="reason-item">· {{ r }}</div>
                  </div>
                  <div v-if="m.payload.ai_insight" class="ai-insight">💡 {{ m.payload.ai_insight }}</div>
                  <div class="card-actions">
                    <el-button v-if="!m.payload.applied" type="primary" size="small" @click="applyPlan(m)">
                      ✅ 按此计划写入今日任务
                    </el-button>
                    <el-tag v-else type="success" size="small">已写入任务</el-tag>
                  </div>
                </div>

                <!-- 汇报卡片 -->
                <div v-else-if="m.kind === 'report'" class="card report-card">
                  <div class="card-head">
                    <span class="card-title">✅ 学习已记录</span>
                    <el-tag size="small" type="success" effect="plain">{{ statusText(m.payload.parsed?.status) }}</el-tag>
                  </div>

                  <div class="metric-row">
                    <div class="metric">
                      <div class="metric-val">{{ m.payload.parsed?.minutes ?? 0 }}<small>分钟</small></div>
                      <div class="metric-label">学习时长</div>
                    </div>
                    <div class="metric">
                      <div class="metric-val">{{ m.payload.parsed?.exercises || '—' }}<small v-if="m.payload.parsed?.exercises">道</small></div>
                      <div class="metric-label">做题</div>
                    </div>
                    <div class="metric">
                      <div class="metric-val">{{ accuracyText(m.payload.parsed) }}</div>
                      <div class="metric-label">正确率</div>
                    </div>
                    <div class="metric">
                      <div class="metric-val">{{ (m.payload.records || []).length }}<small>条</small></div>
                      <div class="metric-label">学习记录</div>
                    </div>
                  </div>

                  <div v-if="m.payload.parsed?.modules?.length" class="tag-row">
                    <span class="row-label">模块</span>
                    <el-tag v-for="mod in m.payload.parsed.modules" :key="mod" size="small" style="margin-right:5px">{{ mod }}</el-tag>
                  </div>

                  <div v-if="m.payload.parsed?.weak_points?.length" class="tag-row">
                    <span class="row-label">薄弱</span>
                    <el-tag v-for="w in m.payload.parsed.weak_points" :key="w" size="small" type="danger" style="margin-right:5px">{{ w }}</el-tag>
                  </div>

                  <div v-if="m.payload.parsed?.difficulty" class="tag-row">
                    <span class="row-label">困难</span>
                    <span class="plain-text">{{ m.payload.parsed.difficulty }}</span>
                  </div>

                  <div v-if="(m.payload.mastery_changes || []).length" class="sub-block">
                    <div class="sub-title">掌握度更新</div>
                    <div v-for="(mc, i) in m.payload.mastery_changes" :key="i" class="mastery-row">
                      <span class="mastery-name">{{ mc.name }}</span>
                      <span class="mastery-arrow">{{ mc.before }} → <b>{{ mc.after }}</b></span>
                    </div>
                  </div>
                  <div v-else class="sub-block muted-note">
                    本次薄弱点未命中知识点库，已直接进入下方补强任务。
                  </div>

                  <div v-if="(m.payload.boosters || []).length" class="sub-block">
                    <div class="sub-title">已安排后续补强</div>
                    <div v-for="(b, i) in m.payload.boosters" :key="i" class="booster-row">
                      <el-tag size="small" type="warning">补强</el-tag>
                      <span class="booster-text">{{ b.module }}</span>
                      <span class="booster-date">{{ b.date }} · {{ b.minutes }} 分钟</span>
                    </div>
                  </div>

                  <div v-if="m.payload.catch_up" class="sub-block">
                    <div class="sub-title">追赶任务</div>
                    <div class="plain-text">{{ m.payload.catch_up }}（降低门槛重启，不累积旧任务）</div>
                  </div>

                  <div v-if="m.payload.ai_insight" class="ai-insight">💡 {{ m.payload.ai_insight }}</div>
                </div>
              </div>
            </div>

            <div v-if="thinking" class="msg bot">
              <div class="who">教练</div>
              <div class="msg-body"><div class="bubble text-bubble thinking">正在分析…</div></div>
            </div>
          </div>

          <div class="quick-row">
            <el-button size="small" @click="quickAsk('今天学什么')">今天学什么</el-button>
            <el-button size="small" @click="quickAsk('明天学什么')">明天学什么</el-button>
            <el-button size="small" @click="quickAsk('我的进度怎么样')">我的进度</el-button>
            <el-button size="small" @click="quickAsk('我的薄弱在哪')">我的薄弱</el-button>
            <el-button size="small" @click="fillExample">填入汇报示例</el-button>
            <el-button size="small" link type="danger" @click="clearChat">清空对话</el-button>
          </div>
          <div class="input-row">
            <el-input
              v-model="input"
              type="textarea"
              :rows="2"
              placeholder="汇报学习或提问，例如：今天资料分析做了20道错6道，学了1小时…（Ctrl+Enter 发送）"
              @keydown.ctrl.enter.prevent="send"
            />
            <el-button type="primary" @click="send" :loading="thinking">发送</el-button>
          </div>
        </el-card>

        <!-- 学习历程时间线 -->
        <el-card header="🕰 学习历程" style="margin-top:16px" v-if="journey && journey.timeline.length">
          <el-timeline>
            <el-timeline-item
              v-for="(t, i) in journey.timeline" :key="i"
              :timestamp="t.date" :type="t.type === 'plan' ? 'warning' : 'primary'"
            >
              <b>{{ t.title }}</b>
              <span v-if="t.minutes" style="color:var(--muted)"> · {{ t.minutes }} 分钟</span>
              <el-tag v-if="t.tag" size="small" style="margin-left:6px">{{ t.tag }}</el-tag>
              <div v-if="t.detail" class="tl-detail">{{ t.detail }}</div>
              <div v-if="t.weak_points && t.weak_points.length" style="margin-top:4px">
                <el-tag v-for="w in t.weak_points" :key="w" size="small" type="danger" style="margin-right:4px">{{ w }}</el-tag>
              </div>
            </el-timeline-item>
          </el-timeline>
        </el-card>
      </el-col>

      <!-- 右：设置 + 概览 + 提案 -->
      <el-col :span="8">
        <el-card header="⚙️ 规划设置">
          <div class="field">
            <label>规划日期</label>
            <el-date-picker v-model="planDate" type="date" style="width:100%" value-format="YYYY-MM-DD" />
          </div>
          <div class="field">
            <label>可用时长</label>
            <div class="hour-row">
              <el-input-number v-model="availHours" :min="0" :max="12" :step="0.5" style="width:120px" />
              <span>小时</span>
            </div>
            <div class="hint">默认工作日 1h / 周末 2h，可临时改</div>
            <div class="presets">
              <el-button size="small" @click="availHours = 0.5">30分</el-button>
              <el-button size="small" @click="availHours = 1">1h</el-button>
              <el-button size="small" @click="availHours = 2">2h</el-button>
              <el-button size="small" @click="availHours = 3">3h</el-button>
            </div>
          </div>
          <el-button type="primary" style="width:100%" @click="planForDate" :loading="thinking">
            🎯 按可用时间规划这天
          </el-button>
        </el-card>

        <el-card header="📊 今日概览" style="margin-top:16px" v-if="quick">
          <div class="kv"><span>当前阶段</span><b>{{ quick.phase || '—' }}</b></div>
          <div class="kv"><span>默认时长</span><b>{{ quick.available_hours }} 小时</b></div>
          <div class="kv"><span>待复习错题</span><b>{{ quick.due_count }} 道</b></div>
          <div class="divider"></div>
          <div class="hint">今日建议安排：</div>
          <div v-for="(s, i) in quick.suggested" :key="i" class="suggest-row">
            <span class="suggest-title">{{ s.title }}</span>
            <span class="suggest-min">{{ s.minutes }}′</span>
          </div>
        </el-card>

        <el-card header="📈 累计统计" style="margin-top:16px" v-if="journey && journey.stats">
          <div class="kv"><span>累计记录</span><b>{{ journey.stats.total_records }} 次</b></div>
          <div class="kv"><span>累计学习</span><b>{{ (journey.stats.total_minutes/60).toFixed(1) }} 小时</b></div>
          <div class="kv"><span>动态补强</span><b>{{ journey.stats.boosters }} 项</b></div>
          <div v-if="journey.weak_points.length" class="weak-box">
            <b>薄弱知识点：</b>
            <el-tag v-for="p in journey.weak_points" :key="p.name" size="small" type="danger"
                    style="margin:3px 4px 0 0">{{ p.name }} {{ p.mastery }}</el-tag>
          </div>
          <el-button link type="primary" @click="loadJourney" style="margin-top:8px">刷新 →</el-button>
        </el-card>

        <!-- 计划调整提案（原 AI 助手功能） -->
        <el-card header="📝 计划调整提案" style="margin-top:16px">
          <template #header>
            <div class="head-row">
              <span>📝 计划调整提案</span>
              <el-button size="small" link type="primary" @click="genProposal" :loading="proposing">生成建议</el-button>
            </div>
          </template>
          <div v-if="!proposals.length" class="empty-note">
            暂无提案。点右上角「生成建议」，我会基于你的真实学习数据提出调整方案，确认后才写入。
          </div>
          <div v-for="p in proposals" :key="p.id" class="proposal-item">
            <div class="proposal-title">{{ p.title }}</div>
            <div class="proposal-reason">{{ p.reason }}</div>
            <div v-if="p.status === 'pending'" class="proposal-actions">
              <el-button size="small" type="primary" @click="accept(p)">确认应用</el-button>
              <el-button size="small" @click="reject(p)">忽略</el-button>
            </div>
            <el-tag v-else :type="p.status === 'accepted' ? 'success' : 'info'" size="small">
              {{ p.status === 'accepted' ? '已应用' : '已忽略' }}
            </el-tag>
          </div>
        </el-card>

        <el-card header="🕘 变更历史（可撤销）" style="margin-top:16px">
          <div v-if="!changes.length" class="empty-note">暂无变更</div>
          <div v-for="c in changes" :key="c.id" class="change-row">
            <span>v{{ c.plan_version }} · {{ c.change_type }}</span>
            <el-button v-if="!c.is_reverted" link type="danger" size="small" @click="revert(c)">撤销</el-button>
            <el-tag v-else size="small">已撤销</el-tag>
          </div>
        </el-card>
      </el-col>
    </el-row>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted, nextTick } from 'vue'
import { api } from '../api'
import { ElMessage } from 'element-plus'

const input = ref('')
const messages = ref<any[]>([])
const thinking = ref(false)
const chatBox = ref<HTMLElement | null>(null)
const planDate = ref(new Date().toISOString().slice(0, 10))
const availHours = ref<number>(1)
const quick = ref<any>(null)
const journey = ref<any>(null)
const aiEnabled = ref(false)
const proposals = ref<any[]>([])
const changes = ref<any[]>([])
const proposing = ref(false)

function statusText(s?: string) {
  return ({ done: '已完成', partial: '部分完成', skip: '未学/受限' } as any)[s || 'done'] || '已完成'
}
function accuracyText(p: any) {
  if (!p || !p.exercises) return '—'
  return Math.round((p.correct || 0) / p.exercises * 100) + '%'
}

async function scrollBottom() {
  await nextTick()
  if (chatBox.value) chatBox.value.scrollTop = chatBox.value.scrollHeight
}

async function loadMessages() {
  try {
    const res: any = await api.coach.messages(60)
    messages.value = res.messages || []
    aiEnabled.value = !!res.ai_enabled
    await scrollBottom()
  } catch { /* 后端未启动 */ }
}
async function loadQuick() {
  try { quick.value = await api.coach.quick() } catch { /* ignore */ }
}
async function loadJourney() {
  try { journey.value = await api.coach.journey(40) } catch { /* ignore */ }
}
async function loadProposals() {
  try {
    proposals.value = await api.ai.proposals()
    changes.value = await api.ai.changes()
  } catch { /* ignore */ }
}

async function send() {
  const text = input.value.trim()
  if (!text || thinking.value) return
  input.value = ''
  // 乐观插入用户消息
  messages.value.push({ id: 'tmp-' + Date.now(), role: 'user', kind: 'text', content: text, payload: {} })
  thinking.value = true
  await scrollBottom()
  try {
    const res: any = await api.coach.chat(text, planDate.value, availHours.value)
    // 用后端返回的真实消息替换临时消息并追加回复
    messages.value = messages.value.filter(m => !String(m.id).startsWith('tmp-'))
    messages.value.push(res.user_message, res.assistant_message)
    await Promise.all([loadJourney(), loadQuick()])
    if (res.kind === 'report') ElMessage.success('学习已记录，补强已安排')
  } catch {
    messages.value.push({
      id: 'err-' + Date.now(), role: 'assistant', kind: 'text',
      content: '处理失败，请检查后端服务是否运行。', payload: {},
    })
  } finally {
    thinking.value = false
    await scrollBottom()
  }
}

async function quickAsk(q: string) {
  input.value = q
  await send()
}
async function planForDate() {
  input.value = `${planDate.value === new Date().toISOString().slice(0, 10) ? '今天' : planDate.value} 学什么`
  await send()
}
function fillExample() {
  input.value = '今天资料分析做了20道，错了6道，主要是增长率和比重题，判断推理做得比较慢，学了1.5小时'
}

async function applyPlan(m: any) {
  try {
    const res: any = await api.coach.applyPlan(m.payload.date, m.payload.blocks, m.id)
    m.payload.applied = true
    ElMessage.success(`已写入 ${res.applied} 项任务到「每日任务」`)
    await Promise.all([loadQuick(), loadJourney()])
  } catch { /* 已由拦截器提示 */ }
}

async function clearChat() {
  try {
    await api.coach.clearMessages()
    messages.value = []
    ElMessage.success('对话已清空')
  } catch { /* ignore */ }
}

async function genProposal() {
  proposing.value = true
  try {
    await api.ai.propose()
    proposals.value = await api.ai.proposals('pending')
    ElMessage.success('已生成建议，请查看并确认')
  } catch { /* ignore */ } finally { proposing.value = false }
}
async function accept(p: any) {
  const r: any = await api.ai.accept(p.id)
  ElMessage.success(`已应用（计划 v${r.plan_version}）`)
  await Promise.all([loadProposals(), loadJourney(), loadQuick()])
}
async function reject(p: any) {
  await api.ai.reject(p.id)
  await loadProposals()
}
async function revert(c: any) {
  await api.ai.revert(c.id)
  ElMessage.success('已撤销')
  await Promise.all([loadProposals(), loadJourney(), loadQuick()])
}

onMounted(async () => {
  await loadMessages()
  await Promise.all([loadQuick(), loadJourney(), loadProposals()])
})
</script>

<style scoped>
.chat-box { height: 460px; overflow-y: auto; padding: 14px; background: #f7f8fc; border: 1px solid var(--line); border-radius: 8px; }
.msg { margin-bottom: 16px; display: flex; gap: 10px; align-items: flex-start; }
.msg.me { flex-direction: row-reverse; }
.who { flex: 0 0 34px; height: 34px; border-radius: 50%; background: #6674a3; color: #fff; font-size: 12px; display: flex; align-items: center; justify-content: center; }
.msg.me .who { background: #2f9e6f; }
.msg-body { max-width: 82%; min-width: 120px; }
.bubble { background: #fff; border: 1px solid var(--line); border-radius: 10px; padding: 10px 13px; line-height: 1.75; font-size: 13.5px; }
.msg.me .bubble { background: #eaf5ef; border-color: #cfe8d9; }
.text-bubble { white-space: pre-wrap; word-break: break-word; }
.thinking { color: var(--muted); }

.welcome { background: #fff; border: 1px solid var(--line); border-radius: 10px; padding: 18px 20px; }
.welcome-title { font-size: 15px; font-weight: 700; margin-bottom: 8px; }
.welcome-text { font-size: 13px; color: #555; line-height: 1.8; }
.welcome-eg { margin-top: 8px; padding: 9px 12px; background: #f3f6ff; border-radius: 6px; font-size: 13px; line-height: 1.7; }
.welcome-chips { display: flex; flex-wrap: wrap; gap: 8px; margin-top: 10px; }
.chip { padding: 5px 12px; background: #eef1fb; border-radius: 14px; font-size: 12.5px; color: #44508a; cursor: pointer; }
.chip:hover { background: #dfe5fa; }

.card { background: #fff; border: 1px solid #dfe3f1; border-radius: 10px; padding: 14px; }
.card-head { display: flex; align-items: center; justify-content: space-between; gap: 8px; }
.card-title { font-weight: 700; font-size: 14px; }
.card-meta { font-size: 12px; color: var(--muted); margin: 5px 0 10px; }
.card-actions { margin-top: 12px; }

.plan-list { border-top: 1px solid var(--line); }
.plan-row { display: flex; align-items: center; gap: 10px; padding: 9px 0; border-bottom: 1px dashed var(--line); }
.plan-idx { flex: 0 0 20px; height: 20px; border-radius: 50%; background: #eef1fb; color: #44508a; font-size: 11.5px; display: flex; align-items: center; justify-content: center; }
.plan-main { flex: 1; min-width: 0; }
.plan-title { font-size: 13.5px; font-weight: 600; }
.plan-sub { font-size: 12px; color: var(--muted); margin-top: 2px; }
.plan-min { flex: 0 0 auto; font-size: 12.5px; color: #44508a; font-weight: 600; }
.reason-box { margin-top: 12px; background: #f8f9fd; border-radius: 6px; padding: 9px 12px; }
.reason-title { font-size: 12px; font-weight: 700; color: #555; margin-bottom: 4px; }
.reason-item { font-size: 12px; color: var(--muted); line-height: 1.8; }

.metric-row { display: flex; gap: 8px; margin: 12px 0; }
.metric { flex: 1; background: #f6f8fd; border-radius: 8px; padding: 9px 6px; text-align: center; }
.metric-val { font-size: 18px; font-weight: 700; color: #2c3a6b; }
.metric-val small { font-size: 11px; font-weight: 400; margin-left: 2px; color: var(--muted); }
.metric-label { font-size: 11.5px; color: var(--muted); margin-top: 3px; }

.tag-row { display: flex; align-items: center; flex-wrap: wrap; gap: 4px; margin: 7px 0; font-size: 12.5px; }
.row-label { flex: 0 0 34px; color: var(--muted); font-size: 12px; }
.plain-text { font-size: 12.5px; color: #555; }

.sub-block { margin-top: 10px; padding-top: 10px; border-top: 1px solid var(--line); }
.sub-title { font-size: 12px; font-weight: 700; color: #555; margin-bottom: 6px; }
.muted-note { font-size: 12px; color: var(--muted); }
.mastery-row { display: flex; justify-content: space-between; font-size: 12.5px; padding: 3px 0; }
.mastery-name { color: #444; }
.mastery-arrow { color: var(--muted); }
.mastery-arrow b { color: #2f9e6f; }
.booster-row { display: flex; align-items: center; gap: 8px; padding: 4px 0; font-size: 12.5px; }
.booster-text { flex: 1; font-weight: 600; }
.booster-date { color: var(--muted); font-size: 12px; }

.ai-insight { background: #fff8e8; border-left: 3px solid #e6a817; padding: 8px 11px; font-size: 12.5px; margin-top: 10px; line-height: 1.7; border-radius: 0 6px 6px 0; }

.quick-row { display: flex; gap: 8px; margin: 12px 0 10px; flex-wrap: wrap; }
.input-row { display: flex; gap: 8px; align-items: flex-end; }
.input-row .el-button { height: 40px; }

.field { margin-bottom: 14px; }
.field label { display: block; font-size: 13px; font-weight: 600; margin-bottom: 6px; }
.hour-row { display: flex; align-items: center; gap: 8px; }
.hint { font-size: 11.5px; color: var(--muted); margin-top: 5px; }
.presets { display: flex; gap: 5px; margin-top: 8px; }
.kv { display: flex; justify-content: space-between; font-size: 13px; padding: 5px 0; }
.kv span { color: var(--muted); }
.divider { height: 1px; background: var(--line); margin: 8px 0; }
.suggest-row { display: flex; justify-content: space-between; gap: 8px; font-size: 12.5px; padding: 4px 0; }
.suggest-title { flex: 1; color: #444; }
.suggest-min { color: #44508a; font-weight: 600; }
.weak-box { margin-top: 10px; font-size: 12px; }

.head-row { display: flex; align-items: center; justify-content: space-between; }
.empty-note { font-size: 12px; color: var(--muted); line-height: 1.7; }
.proposal-item { border: 1px solid var(--line); border-radius: 8px; padding: 10px; margin-bottom: 10px; }
.proposal-title { font-weight: 600; font-size: 13px; }
.proposal-reason { font-size: 12px; color: var(--muted); margin: 5px 0 8px; line-height: 1.6; }
.proposal-actions { display: flex; gap: 6px; }
.change-row { display: flex; align-items: center; justify-content: space-between; font-size: 12px; padding: 6px 0; border-bottom: 1px solid var(--line); }

.tl-detail { color: var(--muted); font-size: 12px; margin-top: 3px; }
@media(max-width:1100px){ .el-col { width: 100% !important; } }
</style>
