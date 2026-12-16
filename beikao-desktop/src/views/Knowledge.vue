<template>
  <div>
    <div class="page-header">
      <div><h2>知识点管理</h2><div class="sub">掌握度综合练习表现、复习结果与测试新鲜度自动计算，不只看勾选</div></div>
      <el-button type="primary" @click="addDialog">+ 新增知识点</el-button>
    </div>

    <el-card>
      <div style="display:flex;gap:10px;margin-bottom:12px;flex-wrap:wrap">
        <el-select v-model="subjectId" placeholder="全部科目" clearable style="width:160px" @change="load">
          <el-option v-for="s in subjects" :key="s.id" :label="s.name" :value="s.id" />
        </el-select>
        <el-select v-model="status" placeholder="全部状态" clearable style="width:160px" @change="load">
          <el-option v-for="x in statuses" :key="x" :label="x" :value="x" />
        </el-select>
      </div>
      <el-table :data="points" size="small">
        <el-table-column prop="name" label="知识点" min-width="180" />
        <el-table-column prop="status" label="状态" width="120">
          <template #default="{row}">
            <span :class="['tag', row.status==='薄弱知识点'?'weak':'']">{{ row.status }}</span>
          </template>
        </el-table-column>
        <el-table-column label="掌握度" width="180">
          <template #default="{row}">
            <el-progress :percentage="Math.round(row.mastery)" :stroke-width="6"
              :color="row.mastery>=70?'#1f9d55':(row.mastery>=40?'#d97706':'#d64545')" />
          </template>
        </el-table-column>
        <el-table-column label="正确率" width="100">
          <template #default="{row}">{{ (row.accuracy*100).toFixed(0) }}%</template>
        </el-table-column>
        <el-table-column prop="review_count" label="复习次数" width="90" />
        <el-table-column label="操作" width="120">
          <template #default="{row}">
            <el-button link type="primary" @click="practice(row)">记录练习</el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-card>

    <el-dialog v-model="showAdd" title="新增知识点" width="460px">
      <el-form :model="form" label-width="90px">
        <el-form-item label="科目">
          <el-select v-model="form.subject_id" style="width:100%">
            <el-option v-for="s in subjects" :key="s.id" :label="s.name" :value="s.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="知识点名称"><el-input v-model="form.name" /></el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="showAdd=false">取消</el-button><el-button type="primary" @click="save">保存</el-button>
      </template>
    </el-dialog>

    <el-dialog v-model="showPractice" title="记录练习结果" width="460px">
      <div style="margin-bottom:12px;color:var(--muted)">知识点：{{ cur?.name }}</div>
      <el-form :model="pf" label-width="90px">
        <el-form-item label="做题数"><el-input-number v-model="pf.exercises" :min="1" :max="500" /></el-form-item>
        <el-form-item label="正确数"><el-input-number v-model="pf.correct" :min="0" :max="pf.exercises" /></el-form-item>
        <el-form-item label="依据"><el-input v-model="pf.evidence" placeholder="如：专项练习 / 模考 / 复习" /></el-form-item>
        <el-form-item label="错误原因"><el-input v-model="pf.note" placeholder="如有错误，写明原因" /></el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="showPractice=false">取消</el-button>
        <el-button type="primary" @click="savePractice">保存并更新掌握度</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { api } from '../api'
import { ElMessage } from 'element-plus'

const subjects = ref<any[]>([])
const points = ref<any[]>([])
const subjectId = ref<number | null>(null)
const status = ref('')
const statuses = ['未学习','学习中','已完成初学','待练习','初步掌握','熟练掌握','需要复习','薄弱知识点']
const showAdd = ref(false)
const showPractice = ref(false)
const cur = ref<any>(null)
const form = ref({ subject_id: 0, name: '' })
const pf = ref({ exercises: 10, correct: 7, evidence: '专项练习', note: '' })

async function load() {
  subjects.value = await api.knowledge.subjects()
  const params: any = {}
  if (subjectId.value) params.subject_id = subjectId.value
  if (status.value) params.status = status.value
  points.value = await api.knowledge.points(params)
}
function addDialog() { form.value = { subject_id: subjects.value[0]?.id || 0, name: '' }; showAdd.value = true }
async function save() {
  await api.knowledge.addPoint(form.value)
  showAdd.value = false; await load(); ElMessage.success('已添加')
}
function practice(row: any) { cur.value = row; pf.value = { exercises: 10, correct: 7, evidence: '专项练习', note: '' }; showPractice.value = true }
async function savePractice() {
  await api.knowledge.updateMastery(cur.value.id, pf.value)
  showPractice.value = false; await load(); ElMessage.success('掌握度已更新')
}
onMounted(load)
</script>
