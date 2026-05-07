<script setup lang="ts">
import { useRouter, useRoute } from 'vue-router'
import { useAuthStore } from '@/stores/auth'
import { ElMessageBox } from 'element-plus'

const router = useRouter()
const route = useRoute()
const auth = useAuthStore()

const menuItems = [
  { path: '/dashboard', icon: 'Monitor', label: '监控大屏' },
  { path: '/detect', icon: 'VideoCamera', label: '智能检测' },
  { path: '/map', icon: 'MapLocation', label: '地图监控' },
  { path: '/defects', icon: 'WarnTriangleFilled', label: '病害管理' },
  { path: '/tasks', icon: 'List', label: '任务工单' },
  { path: '/stats', icon: 'DataAnalysis', label: '统计报告' },
  { path: '/users', icon: 'Avatar', label: '用户管理', adminOnly: true },
]

const ROLE_MAP: Record<string, string> = {
  admin: '管理员', inspector: '巡查员', worker: '维修工', resident: '居民'
}

async function handleLogout() {
  await ElMessageBox.confirm('确认退出登录？', '提示', { type: 'warning' })
  auth.logout()
  router.push('/login')
}
</script>

<template>
  <div class="app-layout">
    <!-- 顶部导航栏 -->
    <header class="topbar">
      <div class="topbar-left">
        <div class="topbar-logo">
          <svg width="24" height="24" viewBox="0 0 32 32" fill="none">
            <rect width="32" height="32" rx="6" fill="#006EFF"/>
            <path d="M8 22 L16 10 L24 22" stroke="white" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round" fill="none"/>
            <circle cx="16" cy="10" r="2" fill="white"/>
          </svg>
          <span class="topbar-title">路面病害智能监管平台</span>
        </div>
        <nav class="topbar-nav">
          <span class="nav-item active">控制台</span>
          <span class="nav-item">产品服务</span>
          <span class="nav-item">帮助文档</span>
        </nav>
      </div>
      <div class="topbar-right">
        <div class="topbar-status">
          <span class="status-dot"></span>
          <span class="status-text">系统运行正常</span>
        </div>
        <el-divider direction="vertical" style="height:20px;margin:0 12px;border-color:rgba(255,255,255,0.15)" />
        <div class="user-dropdown">
          <el-avatar :size="28" style="background:#006EFF;font-size:12px">
            {{ (auth.user?.full_name || auth.user?.username || '?')[0] }}
          </el-avatar>
          <span class="user-name-top">{{ auth.user?.full_name || auth.user?.username }}</span>
          <el-tag
            size="small"
            :type="auth.isAdmin ? 'danger' : auth.isWorker ? 'warning' : 'success'"
            style="margin-left:6px"
          >
            {{ ROLE_MAP[auth.user?.role] || auth.user?.role }}
          </el-tag>
          <el-button
            text
            size="small"
            @click="handleLogout"
            style="color:rgba(255,255,255,0.6);margin-left:8px;padding:0 4px"
          >
            <el-icon><SwitchButton /></el-icon>
            退出
          </el-button>
        </div>
      </div>
    </header>

    <div class="app-body">
      <!-- 左侧白色菜单 -->
      <aside class="sidebar">
        <el-menu
          :default-active="route.path"
          router
          class="side-menu"
        >
          <div class="menu-group-title">监管中心</div>
          <el-menu-item
            v-for="item in menuItems"
            :key="item.path"
            :index="item.path"
            v-show="!item.adminOnly || auth.isAdmin"
          >
            <el-icon><component :is="item.icon" /></el-icon>
            <template #title>{{ item.label }}</template>
          </el-menu-item>
        </el-menu>
        <div class="sidebar-bottom">
          <a href="/report" target="_blank" class="report-entry">
            <el-icon><Cellphone /></el-icon>
            居民上报入口
          </a>
        </div>
      </aside>

      <!-- 主内容区 -->
      <main class="main-content">
        <RouterView />
      </main>
    </div>
  </div>
</template>

<style scoped>
.app-layout { height: 100vh; display: flex; flex-direction: column; background: #f0f2f5; }

/* 顶栏 */
.topbar {
  height: 52px;
  background: #001d40;
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 0 20px;
  flex-shrink: 0;
  z-index: 100;
  border-bottom: 1px solid rgba(255,255,255,0.06);
}
.topbar-left { display: flex; align-items: center; gap: 0; }
.topbar-logo {
  display: flex; align-items: center; gap: 8px;
  padding-right: 24px;
  border-right: 1px solid rgba(255,255,255,0.1);
  margin-right: 0;
}
.topbar-title { color: #fff; font-size: 15px; font-weight: 600; letter-spacing: 0.5px; white-space: nowrap; }
.topbar-nav { display: flex; align-items: center; padding-left: 20px; }
.nav-item {
  color: rgba(255,255,255,0.6); font-size: 13px; padding: 0 16px; height: 52px;
  display: flex; align-items: center; cursor: pointer; transition: color 0.2s;
  border-bottom: 2px solid transparent; margin-bottom: -1px;
}
.nav-item:hover { color: #fff; }
.nav-item.active { color: #fff; border-bottom-color: #006EFF; }

.topbar-right { display: flex; align-items: center; }
.topbar-status { display: flex; align-items: center; gap: 6px; }
.status-dot { width: 7px; height: 7px; border-radius: 50%; background: #52c41a; box-shadow: 0 0 6px #52c41a; }
.status-text { color: rgba(255,255,255,0.5); font-size: 12px; }
.user-dropdown { display: flex; align-items: center; gap: 6px; }
.user-name-top { color: rgba(255,255,255,0.85); font-size: 13px; margin-left: 6px; }

/* 主体 */
.app-body { flex: 1; display: flex; overflow: hidden; }

/* 侧边栏 */
.sidebar {
  width: 200px;
  background: #fff;
  border-right: 1px solid #e8edf3;
  display: flex;
  flex-direction: column;
  flex-shrink: 0;
  overflow-y: auto;
}
.menu-group-title {
  font-size: 11px;
  color: #a0aec0;
  padding: 16px 20px 6px;
  text-transform: uppercase;
  letter-spacing: 1px;
  font-weight: 600;
}
.side-menu {
  border: none;
  flex: 1;
}
.side-menu :deep(.el-menu-item) {
  height: 42px;
  line-height: 42px;
  font-size: 13px;
  color: #4a5568;
  padding: 0 20px;
  border-left: 3px solid transparent;
  transition: all 0.15s;
}
.side-menu :deep(.el-menu-item:hover) {
  background: #f0f6ff !important;
  color: #006EFF;
}
.side-menu :deep(.el-menu-item.is-active) {
  background: #e8f0ff !important;
  color: #006EFF !important;
  border-left-color: #006EFF;
  font-weight: 600;
}
.side-menu :deep(.el-menu-item .el-icon) {
  font-size: 16px;
  margin-right: 8px;
}
.sidebar-bottom {
  padding: 12px 16px;
  border-top: 1px solid #e8edf3;
}
.report-entry {
  display: flex;
  align-items: center;
  gap: 6px;
  color: #006EFF;
  font-size: 12px;
  text-decoration: none;
  padding: 8px 12px;
  border-radius: 6px;
  background: #f0f6ff;
  transition: background 0.2s;
}
.report-entry:hover { background: #dbeafe; }

/* 内容区 */
.main-content {
  flex: 1;
  background: #f0f2f5;
  padding: 20px 24px;
  overflow-y: auto;
}
</style>
