<template>
  <div class="onboarding">
    <header><span class="sun"></span><b>备考日程</b><small>首次设置</small></header>
    <main>
      <div v-if="step === 1" class="setup">
        <p class="eyebrow">STEP 1 / 告诉我你的备考条件</p>
        <h1>先确定什么时候开始、什么时候考、每周能学多久</h1>
        <p class="lead">保存这些条件后，系统会倒排总学习方案。未确认方案前不会直接给你堆每日任务。</p>
        <form @submit.prevent="createPreview">
          <div class="grid"><label>备考开始日期<input v-model="form.plan_start" type="date" required /></label><label>计划结束日期<input v-model="form.plan_end" type="date" required /></label></div>
          <div class="grid"><label>工作日每天可用时间（小时）<input v-model.number="form.weekday_hours" type="number" min="0.25" max="12" step="0.25" required /></label><label>周末每天可用时间（小时）<input v-model.number="form.weekend_hours" type="number" min="0.25" max="16" step="0.25" required /></label></div>
          <div class="grid"><label>目标地区<input v-model="form.region" placeholder="厦门" /></label><label>学历<input v-model="form.education" placeholder="全日制本科" /></label></div>
          <div class="grid"><label>专业类别<input v-model="form.major_category" placeholder="机械类" /></label><label>当前基础<select v-model="form.experience_level"><option>零基础</option><option>有一定基础</option><option>二战或多战</option></select></label></div>
          <fieldset><legend>主要考试目标</legend><div class="grid"><label>考试名称<input v-model="form.examName" placeholder="2027 福建省考" required /></label><label>考试类型<select v-model="form.examCategory"><option>事业单位</option><option>省考</option><option>国考</option></select></label></div><label>预计考试日期（以官方为准）<input v-model="form.examDate" type="date" /></label></fieldset>
          <button class="primary" type="submit" :disabled="loading">{{ loading ? '正在生成总方案…' : '生成总学习方案' }}</button>
        </form>
      </div>

      <div v-else class="preview">
        <p class="eyebrow">STEP 2 / 总方案预览</p>
        <h1>先确认总学习时间和阶段，再进入每天的学习</h1>
        <div class="summary"><div><strong>{{ preview.total_days }}</strong><span>总天数</span></div><div><strong>{{ preview.weekly_hours }}</strong><span>每周小时</span></div><div><strong>{{ preview.estimated_total_hours }}</strong><span>预计总小时</span></div><div><strong>{{ preview.phases.length }}</strong><span>学习阶段</span></div></div>
        <div class="phases"><article v-for="(p,i) in preview.phases" :key="p.code"><i>{{ i+1 }}</i><div><small>{{ p.start_date }} → {{ p.end_date }}</small><h3>{{ p.name }}</h3><p>{{ p.goal }}</p><span>{{ p.weekly_schedule['工作日'] }} · {{ p.weekly_schedule['周末'] }}</span></div></article></div>
        <p class="note">确认后将采用这份总方案替换默认阶段；之后每一次修改都需要你再次确认。</p>
        <div class="actions"><button @click="step=1">返回修改</button><button class="primary" :disabled="loading" @click="confirm">{{ loading ? '正在保存…' : '确认并采用这份方案' }}</button></div>
      </div>
    </main>
  </div>
</template>

<script setup lang="ts">
import { ref } from 'vue'
import { api } from '../api'
const emit = defineEmits<{ completed: [] }>()
const step = ref(1), loading = ref(false), preview = ref<any>({})
const form = ref({
  plan_start: new Date().toISOString().slice(0, 10), plan_end: '2028-03-18',
  weekday_hours: 1, weekend_hours: 2, region: '厦门', education: '全日制本科',
  major_category: '机械类', political_status: '非中共党员', experience_level: '零基础',
  examName: '2028 福建省考', examCategory: '省考', examDate: '2028-03-18'
})
function payload() {
  const { examName, examCategory, examDate, ...profile } = form.value
  return { ...profile, exams: [{ name: examName, category: examCategory, exam_date: examDate || null, date_is_estimate: true, official_url: '' }] }
}
async function createPreview() {
  loading.value = true
  try { preview.value = await api.onboarding.preview(payload()); step.value = 2 } finally { loading.value = false }
}
async function confirm() {
  loading.value = true
  try { await api.onboarding.complete(payload()); emit('completed') } finally { loading.value = false }
}
</script>

<style scoped>
*{box-sizing:border-box}.onboarding{min-height:100vh;background:#f3f4f6;color:#202328;font-family:"Avenir Next","Microsoft YaHei UI",sans-serif;padding:0 28px 35px}.onboarding>header{height:62px;display:flex;align-items:center;gap:9px}.sun{width:27px;height:18px;border-radius:18px 18px 0 0;background:linear-gradient(#ffb66f,#ff7f49);box-shadow:0 8px 0 -7px #ff8050}.onboarding header small{margin-left:auto;color:#8b929d;font-size:10px}.onboarding main{max-width:900px;margin:10px auto;background:#fff;border:1px solid #e3e6ea;border-radius:12px;padding:32px 36px;box-shadow:0 18px 50px rgba(28,39,54,.08)}.eyebrow{font-size:9px;color:#3b7fe2;font-weight:750;letter-spacing:.1em}.onboarding h1{font-size:25px;letter-spacing:-.035em;margin:8px 0}.lead{font-size:11px;color:#727a86;line-height:1.65;margin:0 0 22px}.grid{display:grid;grid-template-columns:1fr 1fr;gap:14px}label{display:grid;gap:6px;font-size:10px;font-weight:650;color:#555d68;margin-bottom:13px}input,select{height:37px;border:1px solid #d9dde4;border-radius:6px;padding:0 10px;font:inherit;font-weight:400;color:#30363e;background:#fff}fieldset{border:1px solid #e5e7ea;border-radius:8px;padding:14px 16px 2px;margin:2px 0 16px}legend{padding:0 6px;font-size:10px;font-weight:700;color:#4d5560}.primary{height:39px;border:0;border-radius:6px;background:#3e8df5;color:#fff;padding:0 17px;font-weight:700;cursor:pointer}.primary:disabled{opacity:.6}.summary{display:grid;grid-template-columns:repeat(4,1fr);gap:9px;margin:22px 0 17px}.summary div{padding:13px;border-radius:7px;background:#f5f8fc;border:1px solid #e2e9f3}.summary strong,.summary span{display:block}.summary strong{font:650 22px Bahnschrift}.summary span{font-size:8px;color:#7c8490;margin-top:3px}.phases{display:grid;gap:7px}.phases article{display:grid;grid-template-columns:29px 1fr;gap:10px;padding:12px;border:1px solid #e4e7eb;border-radius:7px}.phases i{display:grid;place-items:center;width:23px;height:23px;border-radius:50%;background:#eaf4ff;color:#2d6bc4;font:700 9px Bahnschrift;font-style:normal}.phases small{font-size:8px;color:#89909a}.phases h3{margin:3px 0;font-size:12px}.phases p{margin:0 0 4px;font-size:9px;color:#666f7a}.phases span{font-size:8px;color:#9399a2}.note{padding:10px;border-radius:6px;background:#fff8ef;color:#8b622f;font-size:9px;margin-top:15px}.actions{display:flex;justify-content:flex-end;gap:8px;margin-top:17px}.actions button{height:38px;border:1px solid #d9dde4;border-radius:6px;background:#fff;padding:0 16px;cursor:pointer}.actions .primary{background:#3e8df5;color:#fff;border-color:#3e8df5}
</style>
