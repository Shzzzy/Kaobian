<template>
  <div>
    <div class="page-header"><div><h2>系统设置</h2><div class="sub">备考档案、AI 模型、备份恢复；API Key 仅存本机后端，不下发前端</div></div></div>

    <el-tabs v-model="tab">
      <el-tab-pane label="备考档案" name="profile">
        <el-card>
          <el-form :model="profile" label-width="120px" v-if="profile">
            <el-row :gutter="16">
              <el-col :span="12"><el-form-item label="称呼"><el-input v-model="profile.name" /></el-form-item></el-col>
              <el-col :span="12"><el-form-item label="目标地区"><el-input v-model="profile.region" /></el-form-item></el-col>
              <el-col :span="12"><el-form-item label="专业名称"><el-input v-model="profile.major_name" /></el-form-item></el-col>
              <el-col :span="12"><el-form-item label="专业类别"><el-input v-model="profile.major_category" /></el-form-item></el-col>
              <el-col :span="12"><el-form-item label="工作日学习(h)"><el-input-number v-model="profile.weekday_hours" :min="0" :max="8" :step="0.5" /></el-form-item></el-col>
              <el-col :span="12"><el-form-item label="周末学习(h)"><el-input-number v-model="profile.weekend_hours" :min="0" :max="12" :step="0.5" /></el-form-item></el-col>
              <el-col :span="12"><el-form-item label="每周目标(h)"><el-input-number v-model="profile.weekly_target_hours" :min="1" :max="40" /></el-form-item></el-col>
              <el-col :span="12"><el-form-item label="预算下限"><el-input-number v-model="profile.budget_min" :min="0" /></el-form-item></el-col>
              <el-col :span="12"><el-form-item label="预算上限"><el-input-number v-model="profile.budget_max" :min="0" /></el-form-item></el-col>
              <el-col :span="12"><el-form-item label="工作状态"><el-input v-model="profile.work_state" /></el-form-item></el-col>
            </el-row>
            <el-form-item label="工作经历">
              <div v-for="(w, i) in profile.work_units" :key="i" style="display:flex;gap:8px;margin-bottom:6px">
                <el-input v-model="w.unit" placeholder="单位" style="width:35%" />
                <el-input v-model="w.start" placeholder="起始 2020-01" style="width:22%" />
                <el-input v-model="w.end" placeholder="结束 2024-01" style="width:22%" />
                <el-input v-model="w.nature" placeholder="性质" style="width:18%" />
                <el-button link type="danger" @click="profile.work_units.splice(i,1)">删</el-button>
              </div>
              <el-button size="small" @click="profile.work_units.push({unit:'',start:'',end:'',nature:''})">+ 添加一段经历</el-button>
            </el-form-item>
            <el-form-item label="社保记录"><el-switch v-model="profile.has_social_security" /></el-form-item>
            <el-form-item label="基层经历年限"><el-input-number v-model="profile.grassroots_years_claim" :min="0" :step="0.5" /></el-form-item>
            <el-form-item label="备注"><el-input v-model="profile.notes" type="textarea" :rows="3" /></el-form-item>
            <el-form-item>
              <el-button type="primary" @click="saveProfile">保存档案</el-button>
            </el-form-item>
          </el-form>
          <div class="note warn">基层工作经历是否被认定，须根据具体公告和招录单位标准判断。系统只整理材料、提示风险，不自行认定资格。</div>
        </el-card>

        <el-card header="考试目标" style="margin-top:16px">
          <el-table :data="exams" size="small">
            <el-table-column prop="name" label="考试" min-width="180" />
            <el-table-column prop="category" label="类别" width="110" />
            <el-table-column prop="priority" label="优先级" width="90" />
            <el-table-column prop="exam_date" label="预估日期" width="120" />
            <el-table-column label="预估" width="80"><template #default="{row}"><el-tag v-if="row.date_is_estimate" size="small" type="warning">预估</el-tag></template></el-table-column>
            <el-table-column label="操作" width="80"><template #default="{row}"><el-button link type="danger" @click="delExam(row)">删除</el-button></template></el-table-column>
          </el-table>
        </el-card>
      </el-tab-pane>

      <el-tab-pane label="AI 模型" name="ai">
        <el-card>
          <div class="note">支持 OpenAI 兼容接口，可填 DeepSeek / 通义 / 智谱 / Kimi / 豆包 等的兼容地址。Key 只保存在本机后端进程，前端仅显示掩码。</div>
          <el-form :model="ai" label-width="120px" style="max-width:640px">
            <el-form-item label="接口地址"><el-input v-model="ai.base_url" placeholder="https://api.deepseek.com/v1" /></el-form-item>
            <el-form-item label="模型名"><el-input v-model="ai.model" placeholder="deepseek-chat" /></el-form-item>
            <el-form-item label="API Key"><el-input v-model="ai.api_key" type="password" :placeholder="ai.api_key_masked ? '当前：'+ai.api_key_masked+'（留空则不修改）' : '填写密钥'" /></el-form-item>
            <el-form-item label="温度"><el-input-number v-model="ai.temperature" :min="0" :max="1" :step="0.1" /></el-form-item>
            <el-form-item label="超时(秒)"><el-input-number v-model="ai.timeout" :min="10" :max="300" /></el-form-item>
            <el-form-item label="敏感屏蔽"><el-switch v-model="ai.context_mask_enabled" /></el-form-item>
            <el-form-item>
              <el-button type="primary" @click="saveAI">保存配置</el-button>
              <el-tag v-if="ai.configured" type="success" style="margin-left:10px">已配置</el-tag>
              <el-tag v-else type="warning" style="margin-left:10px">未配置</el-tag>
            </el-form-item>
          </el-form>
          <el-collapse>
            <el-collapse-item title="常见厂商接口地址">
              <div style="font-size:13px;line-height:2">
                DeepSeek：https://api.deepseek.com/v1（模型 deepseek-chat）<br>
                智谱：https://open.bigmodel.cn/api/paas/v4（模型 glm-4-plus）<br>
                通义千问：https://dashscope.aliyuncs.com/compatible-mode/v1（模型 qwen-plus）<br>
                Kimi：https://api.moonshot.cn/v1（模型 moonshot-v1-8k）<br>
                豆包：https://ark.cn-beijing.volces.com/api/v3（模型名填你的接入点 ID）
              </div>
            </el-collapse-item>
          </el-collapse>
        </el-card>
      </el-tab-pane>

      <el-tab-pane label="备份恢复" name="backup">
        <el-card>
          <div class="note">建议每周导出一次。恢复前会自动创建当前数据快照，导入前做格式与版本校验，损坏文件不会被误恢复。</div>
          <div style="display:flex;gap:10px;flex-wrap:wrap;margin-bottom:14px">
            <el-button type="primary" @click="doBackup">立即备份</el-button>
            <el-button @click="openImport">导入备份文件</el-button>
            <input ref="fileRef" type="file" accept=".json" style="display:none" @change="onFile" />
          </div>
          <el-descriptions :column="2" border style="margin-bottom:16px" v-if="bstatus">
            <el-descriptions-item label="最近备份">{{ bstatus.last_backup_at || '从未备份' }}</el-descriptions-item>
            <el-descriptions-item label="备份数量">{{ bstatus.backup_count }}</el-descriptions-item>
          </el-descriptions>
          <el-table :data="backups" size="small">
            <el-table-column prop="filename" label="文件名" min-width="220" />
            <el-table-column label="大小" width="100"><template #default="{row}">{{ (row.size_bytes/1024).toFixed(1) }} KB</template></el-table-column>
            <el-table-column prop="kind" label="类型" width="110" />
            <el-table-column label="操作" width="180">
              <template #default="{row}">
                <el-button link type="primary" @click="verify(row)">校验</el-button>
                <el-button link type="danger" @click="restore(row)">恢复</el-button>
              </template>
            </el-table-column>
          </el-table>
        </el-card>
      </el-tab-pane>
    </el-tabs>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { api } from '../api'
import { ElMessage, ElMessageBox } from 'element-plus'

const tab = ref('profile')
const profile = ref<any>(null)
const exams = ref<any[]>([])
const ai = ref<any>({ base_url: '', model: '', api_key: '', api_key_masked: '', temperature: 0.3, timeout: 60, context_mask_enabled: true, configured: false })
const backups = ref<any[]>([])
const bstatus = ref<any>(null)
const fileRef = ref<HTMLInputElement>()

async function loadProfile() { profile.value = await api.profile.get(); exams.value = await api.profile.exams() }
async function saveProfile() { await api.profile.save(profile.value); ElMessage.success('档案已保存'); await loadProfile() }
async function delExam(e: any) { await ElMessageBox.confirm(`删除「${e.name}」？`, '确认'); await api.profile.delExam(e.id); await loadProfile() }

async function loadAI() { ai.value = await api.ai.settings() }
async function saveAI() {
  await api.ai.saveSettings(ai.value)
  ElMessage.success('AI 配置已保存到本机')
  ai.value.api_key = ''
  await loadAI()
}

async function loadBackup() { backups.value = await api.backup.list(); bstatus.value = await api.backup.status() }
async function doBackup() { await api.backup.create(); ElMessage.success('备份完成'); await loadBackup() }
function openImport() { fileRef.value?.click() }
async function onFile(e: Event) {
  const input = e.target as HTMLInputElement
  const file = input.files?.[0]
  if (!file) return
  const fd = new FormData(); fd.append('file', file)
  const base = (import.meta as any).env?.DEV ? '/api' : 'http://127.0.0.1:8766'
  const r: any = await (await fetch(`${base}/backup/import`, { method: 'POST', body: fd })).json()
  ElMessage[r.valid ? 'success' : 'error'](r.message)
  await loadBackup()
  input.value = ''
}
async function verify(row: any) {
  const r: any = await api.backup.verify(row.path)
  ElMessage[r.valid ? 'success' : 'error'](r.message)
}
async function restore(row: any) {
  await ElMessageBox.confirm(`确认从「${row.filename}」恢复？会先创建当前数据快照。`, '警告', { type: 'warning' })
  const r: any = await api.backup.restore(row.path, true)
  ElMessage.success(`恢复完成：${Object.values(r.restored).reduce((a:any,b:any)=>a+b,0)} 条记录`)
  await loadProfile()
}
onMounted(() => { loadProfile(); loadAI(); loadBackup() })
</script>
