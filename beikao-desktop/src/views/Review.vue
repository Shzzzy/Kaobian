<template>
  <div>
    <div class="page-header">
      <div><h2>错题与复习</h2><div class="sub">记录错因与正确思路，按 1/2/4/7/15/30 天自适应间隔复习</div></div>
      <div>
        <el-button type="primary" @click="addDialog">+ 记一道错题</el-button>
      </div>
    </div>

    <div class="stat-grid">
      <div class="stat-card"><div class="label">累计错题</div><div class="value">{{ all.length }}</div></div>
      <div class="stat-card"><div class="label">待复习</div><div class="value">{{ all.filter(m=>!m.mastered).length }}</div></div>
      <div class="stat-card"><div class="label">今日到期</div><div class="value">{{ due.length }}</div></div>
      <div class="stat-card"><div class="label">已掌握</div><div class="value">{{ all.filter(m=>m.mastered).length }}</div></div>
    </div>

    <el-card header="🔁 今日待复习">
      <div v-if="!due.length" style="color:var(--muted)">今日没有到期复习任务</div>
      <div v-for="m in due" :key="m.id" class="task-item">
        <div style="flex:1">
          <span class="tag weak">{{ m.module }}</span> {{ m.stem || '（无题干）' }}
          <div class="meta" style="margin-top:4px">阶段 {{ m.review_stage }} · 下次 {{ m.next_review_date }}</div>
        </div>
        <el-button size="small" type="success" @click="review(m, 'pass')">掌握了</el-button>
        <el-button size="small" @click="review(m, 'fail')">还需练</el-button>
      </div>
    </el-card>

    <el-card header="📖 错题本" style="margin-top:16px">
      <div style="display:flex;gap:10px;margin-bottom:12px">
        <el-select v-model="filterMastered" placeholder="状态" clearable style="width:140px" @change="load">
          <el-option label="待复习" :value="false" /><el-option label="已掌握" :value="true" />
        </el-select>
        <el-input v-model="filterModule" placeholder="按模块筛选" clearable style="width:160px" @change="load" />
      </div>
      <el-table :data="all" size="small">
        <el-table-column prop="created_date" label="日期" width="110" />
        <el-table-column prop="module" label="模块" width="110" />
        <el-table-column prop="stem" label="题干" min-width="180" show-overflow-tooltip />
        <el-table-column prop="error_reason" label="错因" width="130" />
        <el-table-column label="状态" width="100">
          <template #default="{row}"><span :class="['tag', row.mastered?'':'weak']">{{ row.mastered?'已掌握':'待复习' }}</span></template>
        </el-table-column>
        <el-table-column label="操作" width="150">
          <template #default="{row}">
            <el-button link type="primary" @click="view(row)">查看</el-button>
            <el-button link type="danger" @click="del(row)">删除</el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-card>

    <el-dialog v-model="showAdd" title="记一道错题" width="600px">
      <el-form :model="form" label-width="90px">
        <el-row :gutter="12">
          <el-col :span="12"><el-form-item label="日期"><el-date-picker v-model="form.created_date" type="date" value-format="YYYY-MM-DD" style="width:100%" /></el-form-item></el-col>
          <el-col :span="12"><el-form-item label="模块"><el-input v-model="form.module" /></el-form-item></el-col>
        </el-row>
        <el-form-item label="题干摘要"><el-input v-model="form.stem" type="textarea" :rows="2" /></el-form-item>
        <el-form-item label="你的答案"><el-input v-model="form.user_answer" /></el-form-item>
        <el-form-item label="正确答案"><el-input v-model="form.correct_answer" /></el-form-item>
        <el-form-item label="错误原因">
          <el-select v-model="form.error_reason" style="width:100%">
            <el-option v-for="r in reasons" :key="r" :label="r" :value="r" />
          </el-select>
        </el-form-item>
        <el-form-item label="正确思路"><el-input v-model="form.right_thinking" type="textarea" :rows="3" placeholder="写清正确解题过程，不只是答案" /></el-form-item>
      </el-form>
      <template #footer><el-button @click="showAdd=false">取消</el-button><el-button type="primary" @click="save">保存并安排复习</el-button></template>
    </el-dialog>

    <el-dialog v-model="showView" title="错题详情" width="600px">
      <div v-if="cur" style="line-height:1.9">
        <p><b>日期：</b>{{ cur.created_date }} · <b>模块：</b>{{ cur.module }}</p>
        <p><b>题干：</b>{{ cur.stem }}</p>
        <p><b>你的答案：</b><span style="color:var(--red)">{{ cur.user_answer }}</span> · <b>正确答案：</b><span style="color:var(--green)">{{ cur.correct_answer }}</span></p>
        <p><b>错因：</b>{{ cur.error_reason }}</p>
        <div class="note"><b>正确思路：</b>{{ cur.right_thinking }}</div>
        <p style="color:var(--muted)">复习阶段 {{ cur.review_stage }} · 下次复习 {{ cur.next_review_date }} · 重复犯错 {{ cur.repeat_count }} 次</p>
      </div>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { api } from '../api'
import { ElMessage } from 'element-plus'

const all = ref<any[]>([])
const due = ref<any[]>([])
const filterMastered = ref<boolean | null>(null)
const filterModule = ref('')
const showAdd = ref(false)
const showView = ref(false)
const cur = ref<any>(null)
const reasons = ['知识点不会','解题方法错误','公式记忆错误','审题错误','计算错误','时间分配不合理','选项辨析错误','其他原因']
const form = ref<any>({
  created_date: new Date().toISOString().slice(0,10), module: '', stem: '',
  user_answer: '', correct_answer: '', error_reason: '知识点不会', right_thinking: '',
})

async function load() {
  const params: any = {}
  if (filterMastered.value !== null) params.mastered = filterMastered.value
  if (filterModule.value) params.module = filterModule.value
  all.value = await api.review.mistakes(params)
  due.value = await api.review.due()
}
function addDialog() {
  form.value = {
    created_date: new Date().toISOString().slice(0, 10), module: '', stem: '',
    user_answer: '', correct_answer: '', error_reason: '知识点不会', right_thinking: '',
  }
  showAdd.value = true
}
async function save() {
  await api.review.add(form.value)
  showAdd.value = false; await load(); ElMessage.success('已保存，复习已排期')
}
function view(m: any) { cur.value = m; showView.value = true }
async function del(m: any) { await api.review.del(m.id); await load() }
async function review(m: any, result: string) {
  await api.review.submit({ mistake_id: m.id, result })
  ElMessage.success(result === 'pass' ? '已掌握，间隔已延长' : '已记录，间隔缩短')
  await load()
}
onMounted(load)
</script>
