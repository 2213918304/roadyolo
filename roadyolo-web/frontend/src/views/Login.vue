<script setup lang="ts">
import { ref, reactive } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { useAuthStore } from '@/stores/auth'

const router = useRouter()
const authStore = useAuthStore()
const loading = ref(false)
const form = reactive({ username: '', password: '' })

async function handleLogin() {
  if (!form.username || !form.password) {
    ElMessage.warning('请输入用户名和密码')
    return
  }
  loading.value = true
  try {
    await authStore.login(form.username, form.password)
    router.push('/dashboard')
  } catch (e: any) {
    ElMessage.error(e || '用户名或密码错误')
  } finally {
    loading.value = false
  }
}

function quickLogin(username: string, pwd: string) {
  form.username = username
  form.password = pwd
}
</script>

<template>
  <div class="login-page">
    <!-- 左侧品牌区 -->
    <div class="brand-side">
      <div class="brand-top">
        <div class="brand-logo">
          <svg width="32" height="32" viewBox="0 0 32 32" fill="none">
            <rect width="32" height="32" rx="8" fill="#006EFF"/>
            <path d="M8 22 L16 10 L24 22" stroke="white" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round" fill="none"/>
            <circle cx="16" cy="10" r="2" fill="white"/>
          </svg>
          <span class="brand-name">路面监管平台</span>
        </div>
      </div>
      <div class="brand-center">
        <div class="brand-illustration">
          <div class="road-graphic">
            <div class="road-line" v-for="i in 5" :key="i" :style="{ animationDelay: i * 0.3 + 's' }"></div>
          </div>
          <div class="scan-ring"></div>
          <div class="scan-ring ring2"></div>
          <div class="center-icon"><el-icon :size="36" color="#fff"><MapLocation /></el-icon></div>
        </div>
        <h1 class="brand-title">智慧城市路面病害<br/>智能监管系统</h1>
        <p class="brand-desc">基于 YOLOv8x 深度学习 · 实时检测 · 多角色协同管理</p>
        <div class="brand-stats">
          <div class="stat-item">
            <div class="stat-n">7</div>
            <div class="stat-l">病害类别</div>
          </div>
          <div class="stat-divider"></div>
          <div class="stat-item">
            <div class="stat-n">66.4%</div>
            <div class="stat-l">mAP50精度</div>
          </div>
          <div class="stat-divider"></div>
          <div class="stat-item">
            <div class="stat-n">36fps</div>
            <div class="stat-l">推理速度</div>
          </div>
        </div>
      </div>
      <div class="brand-footer">
        <span>© 2026 智慧城市路面监管系统</span>
      </div>
    </div>

    <!-- 右侧登录区 -->
    <div class="form-side">
      <div class="form-card">
        <div class="form-header">
          <h2>账号登录</h2>
          <p>欢迎使用路面病害智能监管平台</p>
        </div>

        <el-form @submit.prevent="handleLogin" class="login-form">
          <div class="field-label">用户名</div>
          <el-input
            v-model="form.username"
            placeholder="请输入用户名"
            size="large"
            prefix-icon="User"
            class="login-input"
          />
          <div class="field-label" style="margin-top:20px">密码</div>
          <el-input
            v-model="form.password"
            type="password"
            placeholder="请输入密码"
            size="large"
            prefix-icon="Lock"
            show-password
            class="login-input"
            @keyup.enter="handleLogin"
          />
          <el-button
            type="primary"
            size="large"
            :loading="loading"
            @click="handleLogin"
            class="login-btn"
          >
            {{ loading ? '登录中...' : '立即登录' }}
          </el-button>
        </el-form>

        <div class="quick-title">
          <span class="line"></span>
          <span class="text">快速体验</span>
          <span class="line"></span>
        </div>
        <div class="quick-btns">
          <button class="quick-btn admin" @click="quickLogin('admin','admin123')">
            <span class="role-icon"><el-icon><UserFilled /></el-icon></span>
            <span class="role-name">管理员</span>
            <span class="role-sub">admin</span>
          </button>
          <button class="quick-btn inspector" @click="quickLogin('inspector1','123456')">
            <span class="role-icon"><el-icon><View /></el-icon></span>
            <span class="role-name">巡查员</span>
            <span class="role-sub">inspector1</span>
          </button>
          <button class="quick-btn worker" @click="quickLogin('worker1','123456')">
            <span class="role-icon"><el-icon><Tools /></el-icon></span>
            <span class="role-name">维修工</span>
            <span class="role-sub">worker1</span>
          </button>
        </div>

        <div class="resident-entry">
          <a href="/report" target="_blank">
            <el-icon><Link /></el-icon>
            居民上报入口（无需登录）
          </a>
        </div>
      </div>
    </div>
  </div>
</template>

<style scoped>
* { box-sizing: border-box; }
.login-page {
  display: flex;
  min-height: 100vh;
  background: #001529;
}

/* ---- 左侧品牌区 ---- */
.brand-side {
  flex: 1;
  background: linear-gradient(160deg, #001d40 0%, #003580 40%, #0052d9 100%);
  display: flex;
  flex-direction: column;
  padding: 32px 48px;
  position: relative;
  overflow: hidden;
}
.brand-side::after {
  content: '';
  position: absolute;
  width: 500px; height: 500px;
  border-radius: 50%;
  background: radial-gradient(circle, rgba(0,110,255,0.25) 0%, transparent 70%);
  bottom: -150px; right: -150px;
  pointer-events: none;
}
.brand-top { margin-bottom: auto; }
.brand-logo {
  display: flex;
  align-items: center;
  gap: 10px;
}
.brand-name {
  color: #fff;
  font-size: 18px;
  font-weight: 700;
  letter-spacing: 1px;
}
.brand-center {
  flex: 1;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  text-align: center;
  padding: 40px 0;
}
.brand-illustration {
  position: relative;
  width: 180px;
  height: 180px;
  margin-bottom: 32px;
}
.scan-ring {
  position: absolute;
  inset: 0;
  border-radius: 50%;
  border: 2px solid rgba(0,200,255,0.4);
  animation: scanPulse 2.5s ease-in-out infinite;
}
.ring2 {
  inset: 16px;
  border-color: rgba(0,200,255,0.25);
  animation-delay: 1.2s;
}
@keyframes scanPulse {
  0%, 100% { transform: scale(1); opacity: 0.6; }
  50% { transform: scale(1.08); opacity: 1; }
}
.road-graphic {
  position: absolute;
  inset: 0;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
}
.road-line {
  width: 3px;
  height: 60%;
  background: linear-gradient(to bottom, transparent, rgba(0,200,255,0.6), transparent);
  border-radius: 2px;
  animation: roadFlow 2s ease-in-out infinite;
}
@keyframes roadFlow {
  0%, 100% { opacity: 0.3; transform: scaleY(0.8); }
  50% { opacity: 1; transform: scaleY(1); }
}
.center-icon {
  position: absolute;
  top: 50%; left: 50%;
  transform: translate(-50%, -50%);
  display: flex; align-items: center; justify-content: center;
  width: 52px; height: 52px;
  filter: drop-shadow(0 0 20px rgba(0,200,255,0.5));
}
.brand-title {
  color: #fff;
  font-size: 26px;
  font-weight: 700;
  line-height: 1.5;
  margin: 0 0 12px;
}
.brand-desc {
  color: rgba(255,255,255,0.55);
  font-size: 13px;
  margin: 0 0 32px;
  letter-spacing: 0.5px;
}
.brand-stats {
  display: flex;
  align-items: center;
  gap: 0;
  background: rgba(255,255,255,0.07);
  border: 1px solid rgba(255,255,255,0.1);
  border-radius: 12px;
  padding: 16px 32px;
}
.stat-item { text-align: center; padding: 0 24px; }
.stat-n { font-size: 22px; font-weight: 700; color: #00c8ff; }
.stat-l { font-size: 12px; color: rgba(255,255,255,0.5); margin-top: 2px; }
.stat-divider { width: 1px; height: 36px; background: rgba(255,255,255,0.15); }
.brand-footer {
  color: rgba(255,255,255,0.25);
  font-size: 12px;
  text-align: center;
  margin-top: auto;
  padding-top: 16px;
}

/* ---- 右侧登录区 ---- */
.form-side {
  width: 480px;
  background: #f5f7fa;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 40px 32px;
}
.form-card {
  width: 100%;
  max-width: 380px;
}
.form-header { margin-bottom: 32px; }
.form-header h2 {
  font-size: 26px;
  font-weight: 700;
  color: #1a2c52;
  margin: 0 0 6px;
}
.form-header p {
  color: #8898aa;
  font-size: 13px;
  margin: 0;
}
.field-label {
  font-size: 13px;
  font-weight: 500;
  color: #3d4966;
  margin-bottom: 6px;
}
.login-input :deep(.el-input__wrapper) {
  background: #fff;
  border: 1px solid #d9e2f0;
  border-radius: 6px;
  box-shadow: none !important;
  transition: border-color 0.2s;
}
.login-input :deep(.el-input__wrapper:hover) { border-color: #006EFF; }
.login-input :deep(.el-input__wrapper.is-focus) {
  border-color: #006EFF;
  box-shadow: 0 0 0 2px rgba(0,110,255,0.12) !important;
}
.login-input :deep(.el-input__inner) { color: #1a2c52; }
.login-btn {
  width: 100%;
  margin-top: 24px;
  height: 44px;
  font-size: 15px;
  font-weight: 600;
  background: linear-gradient(90deg, #006EFF 0%, #0052d9 100%);
  border: none;
  border-radius: 6px;
  letter-spacing: 1px;
  box-shadow: 0 4px 16px rgba(0,110,255,0.35);
  transition: opacity 0.2s, transform 0.1s;
}
.login-btn:hover { opacity: 0.92; transform: translateY(-1px); }
.login-btn:active { transform: translateY(0); }

.quick-title {
  display: flex;
  align-items: center;
  gap: 10px;
  margin: 28px 0 16px;
}
.quick-title .line { flex: 1; height: 1px; background: #e4eaf3; }
.quick-title .text { font-size: 12px; color: #a0aec0; white-space: nowrap; }

.quick-btns { display: grid; grid-template-columns: repeat(3, 1fr); gap: 10px; }
.quick-btn {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 4px;
  padding: 12px 8px;
  border-radius: 8px;
  border: 1.5px solid #e4eaf3;
  background: #fff;
  cursor: pointer;
  transition: all 0.2s;
}
.quick-btn:hover { border-color: #006EFF; background: #f0f6ff; transform: translateY(-2px); }
.quick-btn.admin:hover { border-color: #f5222d; background: #fff1f0; }
.quick-btn.inspector:hover { border-color: #52c41a; background: #f6ffed; }
.quick-btn.worker:hover { border-color: #fa8c16; background: #fff7e6; }
.role-icon { font-size: 20px; display:flex; align-items:center; justify-content:center; }
.role-name { font-size: 13px; font-weight: 600; color: #1a2c52; }
.role-sub { font-size: 11px; color: #a0aec0; }

.resident-entry {
  text-align: center;
  margin-top: 24px;
}
.resident-entry a {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  color: #006EFF;
  font-size: 13px;
  text-decoration: none;
  transition: opacity 0.2s;
}
.resident-entry a:hover { opacity: 0.75; }
</style>
