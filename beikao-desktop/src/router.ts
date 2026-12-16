import { createRouter, createWebHashHistory } from 'vue-router'

const routes = [
  { path: '/', name: 'dashboard', component: () => import('./views/Dashboard.vue'), meta: { title: '学习驾驶舱' } },
  { path: '/coach', name: 'coach', component: () => import('./views/Coach.vue'), meta: { title: 'AI 教练' } },
  { path: '/plan', name: 'plan', component: () => import('./views/Plan.vue'), meta: { title: '学习计划' } },
  { path: '/tasks', name: 'tasks', component: () => import('./views/Tasks.vue'), meta: { title: '每日任务' } },
  { path: '/knowledge', name: 'knowledge', component: () => import('./views/Knowledge.vue'), meta: { title: '知识点管理' } },
  { path: '/review', name: 'review', component: () => import('./views/Review.vue'), meta: { title: '错题与复习' } },
  { path: '/resources', name: 'resources', component: () => import('./views/Resources.vue'), meta: { title: '课程与资料' } },
  // 旧「AI 助手」入口已并入 AI 教练
  { path: '/ai', redirect: '/coach' },
  { path: '/settings', name: 'settings', component: () => import('./views/Settings.vue'), meta: { title: '系统设置' } },
]

export default createRouter({
  history: createWebHashHistory(),
  routes,
})
