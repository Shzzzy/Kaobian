<template>
  <div>
    <div class="page-header">
      <div><h2>课程与资料</h2><div class="sub">管理课程、教材与真题，跟踪预算（初始 ¥500–1000）</div></div>
      <el-button type="primary" @click="addDialog">+ 添加资料</el-button>
    </div>

    <div class="stat-grid">
      <div class="stat-card"><div class="label">资料总数</div><div class="value">{{ list.length }}</div></div>
      <div class="stat-card"><div class="label">已投入</div><div class="value">¥{{ spent.toFixed(0) }}</div></div>
      <div class="stat-card"><div class="label">待更新</div><div class="value">{{ list.filter(m=>m.need_update).length }}</div></div>
      <div class="stat-card"><div class="label">预算区间</div><div class="value" style="font-size:17px">¥500–1000</div></div>
    </div>

    <el-card>
      <el-table :data="list" size="small">
        <el-table-column prop="name" label="资料名称" min-width="200" show-overflow-tooltip />
        <el-table-column prop="material_type" label="类型" width="100" />
        <el-table-column prop="source" label="来源" width="100" />
        <el-table-column label="价格" width="90"><template #default="{row}">¥{{ row.price }}</template></el-table-column>
        <el-table-column label="学习进度" width="150">
          <template #default="{row}"><el-progress :percentage="Math.round(row.progress)" :stroke-width="5" /></template>
        </el-table-column>
        <el-table-column label="需更新" width="80">
          <template #default="{row}"><el-tag v-if="row.need_update" type="warning" size="small">需更新</el-tag><span v-else>—</span></template>
        </el-table-column>
        <el-table-column label="操作" width="120">
          <template #default="{row}">
            <el-button link type="primary" @click="edit(row)">编辑</el-button>
            <el-button link type="danger" @click="del(row)">删除</el-button>
          </template>
        </el-table-column>
      </el-table>
      <div class="note">购买策略：先买一套适合零基础的基础体系用 4–6 周，跟得上再针对薄弱科目买单科课；不买全家桶、协议班、押题卷。时政与本土政策注意更新版本。</div>
    </el-card>

    <el-dialog v-model="show" :title="editing?'编辑资料':'添加资料'" width="560px">
      <el-form :model="form" label-width="90px">
        <el-form-item label="名称"><el-input v-model="form.name" /></el-form-item>
        <el-row :gutter="12">
          <el-col :span="12"><el-form-item label="类型">
            <el-select v-model="form.material_type" style="width:100%">
              <el-option v-for="t in types" :key="t" :label="t" :value="t" />
            </el-select>
          </el-form-item></el-col>
          <el-col :span="12"><el-form-item label="来源"><el-input v-model="form.source" placeholder="官方 / 闲鱼 / 其他" /></el-form-item></el-col>
        </el-row>
        <el-row :gutter="12">
          <el-col :span="12"><el-form-item label="价格"><el-input-number v-model="form.price" :min="0" style="width:100%" /></el-form-item></el-col>
          <el-col :span="12"><el-form-item label="进度%"><el-input-number v-model="form.progress" :min="0" :max="100" style="width:100%" /></el-form-item></el-col>
        </el-row>
        <el-form-item label="版本/年份"><el-input v-model="form.version" placeholder="如 2027版" /></el-form-item>
        <el-form-item label="需更新"><el-switch v-model="form.need_update" /></el-form-item>
        <el-form-item label="备注"><el-input v-model="form.note" type="textarea" :rows="2" /></el-form-item>
      </el-form>
      <template #footer><el-button @click="show=false">取消</el-button><el-button type="primary" @click="save">保存</el-button></template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { computed, ref, onMounted } from 'vue'
import { api } from '../api'
import { ElMessage } from 'element-plus'

const list = ref<any[]>([])
const show = ref(false)
const editing = ref(false)
const types = ['行测课程','申论课程','公基课程','真题','教材','时政资料','其他']
const form = ref<any>({ name: '', material_type: '行测课程', source: '', price: 0, progress: 0, version: '', need_update: false, note: '' })
const spent = computed(() => list.value.reduce((a, m) => a + (m.price || 0), 0))

async function load() { list.value = await api.resources.list() }
function addDialog() { editing.value = false; form.value = { name: '', material_type: '行测课程', source: '', price: 0, progress: 0, version: '', need_update: false, note: '' }; show.value = true }
function edit(m: any) { editing.value = true; form.value = { ...m }; show.value = true }
async function save() {
  if (editing.value) await api.resources.patch(form.value.id, form.value)
  else await api.resources.add(form.value)
  show.value = false; await load(); ElMessage.success('已保存')
}
async function del(m: any) { await api.resources.del(m.id); await load() }
onMounted(load)
</script>
