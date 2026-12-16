<template>
  <el-container style="height: 100vh">
    <el-aside width="210px" style="background:#1f2740;overflow:hidden">
      <div class="logo">
        <div style="font-size:17px;font-weight:700">备考学习历程</div>
        <div style="font-size:11px;opacity:.65;margin-top:3px">2026.12 — 2028.03</div>
      </div>
      <el-menu
        :default-active="$route.path"
        router
        background-color="#1f2740"
        text-color="#aab3cc"
        active-text-color="#ffffff"
        style="border:none"
      >
        <el-menu-item index="/"><el-icon><DataBoard /></el-icon>学习驾驶舱</el-menu-item>
        <el-menu-item index="/coach"><el-icon><ChatDotRound /></el-icon>AI 教练</el-menu-item>
        <el-menu-item index="/plan"><el-icon><Calendar /></el-icon>学习计划</el-menu-item>
        <el-menu-item index="/tasks"><el-icon><List /></el-icon>每日任务</el-menu-item>
        <el-menu-item index="/knowledge"><el-icon><Reading /></el-icon>知识点管理</el-menu-item>
        <el-menu-item index="/review"><el-icon><EditPen /></el-icon>错题与复习</el-menu-item>
        <el-menu-item index="/resources"><el-icon><Files /></el-icon>课程与资料</el-menu-item>
        <el-menu-item index="/settings"><el-icon><Setting /></el-icon>系统设置</el-menu-item>
      </el-menu>
      <div class="aside-foot">
        <div :class="['dot', aiOk ? 'ok' : '']"></div>
        {{ aiOk ? 'AI 已配置' : 'AI 未配置' }}
      </div>
    </el-aside>
    <el-container>
      <el-header height="52px" class="topbar">
        <div style="font-weight:600">{{ $route.meta.title }}</div>
        <div style="color:var(--muted);font-size:13px">{{ today }} · {{ weekday }} · 数据仅存本机</div>
      </el-header>
      <el-main>
        <router-view />
        <div class="disclaimer" style="margin-top:26px;border-top:1px solid var(--line);padding-top:12px">
          所有考试时间、基层工作经历认定、专业目录均以官方公告为准。本工具为个人备考辅助，不构成报考承诺。学习数据仅保存在本机 SQLite 数据库，调用 AI 时会按需发送选定上下文（可在设置中屏蔽敏感字段）。
        </div>
      </el-main>
    </el-container>
  </el-container>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { api } from './api'

const today = new Date().toISOString().slice(0, 10)
const weekday = ['周日','周一','周二','周三','周四','周五','周六'][new Date().getDay()]
const aiOk = ref(false)

onMounted(async () => {
  try {
    const s: any = await api.ai.settings()
    aiOk.value = s.configured
  } catch { /* 后端未启动 */ }
})
</script>

<style scoped>
.logo { padding: 20px 18px; color: #fff; border-bottom: 1px solid rgba(255,255,255,.08); }
.aside-foot { position: absolute; bottom: 16px; left: 18px; color: #aab3cc; font-size: 12px; display: flex; align-items: center; gap: 7px; }
.dot { width: 8px; height: 8px; border-radius: 50%; background: #d64545; }
.dot.ok { background: #1f9d55; }
.topbar { display: flex; align-items: center; justify-content: space-between; background: #fff; border-bottom: 1px solid var(--line); }
</style>
