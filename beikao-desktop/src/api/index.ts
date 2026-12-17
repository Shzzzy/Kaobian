import axios from 'axios'
import { ElMessage } from 'element-plus'

// 开发模式走 vite 代理 /api；Tauri 打包后指向本地后端
const base = (import.meta as any).env?.DEV ? '/api' : 'http://127.0.0.1:8766'
const http = axios.create({ baseURL: base, timeout: 90000 })

http.interceptors.response.use(
  (r) => r.data,
  (e) => {
    const msg = e.response?.data?.detail || e.message || '请求失败'
    ElMessage.error(typeof msg === 'string' ? msg : JSON.stringify(msg))
    return Promise.reject(e)
  },
)

// 拦截器已解包 response.data，故各方法直接返回业务数据
export const api: any = {
  onboarding: {
    status: () => http.get('/onboarding/status'),
    preview: (data: any) => http.post('/onboarding/preview', data),
    complete: (data: any) => http.post('/onboarding/complete', data),
  },
  assistant: {
    previewCheckin: (data: any) => http.post('/assistant/checkin/preview', data),
    confirmCheckin: (data: any) => http.post('/assistant/checkin/confirm', data),
  },
  // 档案与目标
  profile: {
    get: () => http.get('/profile'),
    save: (data: any) => http.put('/profile', data),
    exams: () => http.get('/profile/exams'),
    addExam: (data: any) => http.post('/profile/exams', data),
    delExam: (id: number) => http.delete(`/profile/exams/${id}`),
  },
  // 计划与任务
  plan: {
    phases: () => http.get('/plan/phases'),
    currentPhase: () => http.get('/plan/current-phase'),
    dashboard: (on?: string) => http.get('/plan/dashboard', { params: { on } }),
    tasks: (params?: any) => http.get('/plan/tasks', { params }),
    addTask: (data: any) => http.post('/plan/tasks', data),
    patchTask: (id: number, data: any) => http.patch(`/plan/tasks/${id}`, data),
    delTask: (id: number) => http.delete(`/plan/tasks/${id}`),
    generate: (on: string, persist = false) => http.post('/plan/tasks/generate', null, { params: { on, persist } }),
  },
  // 学习记录
  records: {
    list: (params?: any) => http.get('/records', { params }),
    add: (data: any) => http.post('/records', data),
    del: (id: number) => http.delete(`/records/${id}`),
  },
  // 知识点
  knowledge: {
    subjects: () => http.get('/knowledge/subjects'),
    points: (params?: any) => http.get('/knowledge/points', { params }),
    addPoint: (data: any) => http.post('/knowledge/points', data),
    updateMastery: (id: number, data: any) => http.post(`/knowledge/points/${id}/mastery`, data),
  },
  // 错题与复习
  review: {
    mistakes: (params?: any) => http.get('/review/mistakes', { params }),
    add: (data: any) => http.post('/review/mistakes', data),
    patch: (id: number, data: any) => http.patch(`/review/mistakes/${id}`, data),
    del: (id: number) => http.delete(`/review/mistakes/${id}`),
    due: () => http.get('/review/due'),
    submit: (data: any) => http.post('/review/review', data),
  },
  // 资料
  resources: {
    list: () => http.get('/resources'),
    knowledgeLinks: (subject = '') => http.get('/resources/knowledge-links', { params: { subject } }),
    add: (data: any) => http.post('/resources', data),
    patch: (id: number, data: any) => http.patch(`/resources/${id}`, data),
    del: (id: number) => http.delete(`/resources/${id}`),
  },
  // 招考官方入口与官方职位表
  recruitment: {
    sources: () => http.get('/recruitment/sources'),
    positions: () => http.get('/recruitment/positions'),
    importPositions: (data: FormData) => http.post('/recruitment/import', data),
  },
  // 智能教练（统一对话入口 / 消息持久化 / 当日规划 / 学习历程）
  coach: {
    chat: (text: string, date?: string, available_hours?: number) =>
      http.post('/coach/chat', { text, date, available_hours }),
    messages: (limit = 60) => http.get('/coach/messages', { params: { limit } }),
    clearMessages: () => http.delete('/coach/messages'),
    quick: () => http.get('/coach/quick'),
    parse: (text: string) => http.post('/coach/parse', { text }),
    report: (text: string, date?: string) => http.post('/coach/report', { text, date }),
    plan: (date?: string, available_hours?: number) =>
      http.post('/coach/plan', { date, available_hours }),
    applyPlan: (date: string, blocks: any[], message_id?: number) =>
      http.post('/coach/plan/apply', { date, blocks, message_id }),
    journey: (limit?: number) => http.get('/coach/journey', { params: { limit } }),
  },
  // AI
  ai: {
    chat: (message: string) => http.post('/ai/chat', { message }),
    history: () => http.get('/ai/history'),
    clear: () => http.delete('/ai/history'),
    propose: () => http.post('/ai/propose'),
    proposals: (status?: string) => http.get('/ai/proposals', { params: { status } }),
    accept: (id: number) => http.post(`/ai/proposals/${id}/accept`),
    reject: (id: number) => http.post(`/ai/proposals/${id}/reject`),
    changes: () => http.get('/ai/changes'),
    revert: (id: number) => http.post(`/ai/changes/${id}/revert`),
    settings: () => http.get('/ai/settings'),
    saveSettings: (data: any) => http.put('/ai/settings', data),
  },
  // 备份
  backup: {
    create: () => http.post('/backup'),
    list: () => http.get('/backup'),
    verify: (path: string) => http.post('/backup/verify', { path }),
    restore: (path: string, snapshot = true) => http.post('/backup/restore', { path, snapshot }),
    status: () => http.get('/backup/status'),
  },
}

export default http
