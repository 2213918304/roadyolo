<script setup lang="ts">
import { ref, onMounted, reactive } from 'vue'
import { ElMessage } from 'element-plus'
import { userApi, authApi } from '@/api'

const users = ref<any[]>([])
const total = ref(0)
const loading = ref(false)
const createVisible = ref(false)
const createForm = reactive({ username: '', password: '', full_name: '', role: 'inspector', district: '', phone: '' })

const ROLE_CN: Record<string, string> = { admin:'管理员', inspector:'巡查员', worker:'维修工', resident:'居民' }
const ROLE_TYPE: Record<string, string> = { admin:'danger', inspector:'success', worker:'warning', resident:'primary' }

async function load() {
  loading.value = true
  try {
    const res: any = await userApi.list()
    users.value = res.items || []
    total.value = res.total || 0
  } finally { loading.value = false }
}

async function toggleActive(row: any) {
  await userApi.update(row.id, { is_active: !row.is_active })
  ElMessage.success(row.is_active ? '已停用' : '已启用')
  load()
}

async function submitCreate() {
  await authApi.register(createForm)
  ElMessage.success('用户已创建')
  createVisible.value = false
  Object.assign(createForm, { username:'', password:'', full_name:'', role:'inspector', district:'', phone:'' })
  load()
}

onMounted(load)
</script>

<template>
  <div class="users-page">
    <div class="page-header">
      <div class="page-title">
        <el-icon color="#006EFF"><Avatar /></el-icon>
        <h2>用户管理</h2>
        <el-tag type="info" size="small">共 {{ total }} 人</el-tag>
      </div>
      <el-button type="primary" size="small" @click="createVisible = true"><el-icon><Plus /></el-icon> 新建用户</el-button>
    </div>

    <el-table :data="users" v-loading="loading" class="dark-table" style="width:100%">
      <el-table-column prop="id" label="ID" width="65" />
      <el-table-column prop="username" label="用户名" width="130" />
      <el-table-column prop="full_name" label="姓名" width="110" />
      <el-table-column label="角色" width="100">
        <template #default="{ row }">
          <el-tag :type="ROLE_TYPE[row.role] as any" size="small">{{ ROLE_CN[row.role] || row.role }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column prop="district" label="负责区域" width="100" />
      <el-table-column prop="phone" label="手机号" width="130" />
      <el-table-column prop="email" label="邮箱" show-overflow-tooltip />
      <el-table-column label="状态" width="80">
        <template #default="{ row }">
          <el-tag :type="row.is_active ? 'success' : 'danger'" size="small">{{ row.is_active ? '启用' : '停用' }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="创建时间" width="110">
        <template #default="{ row }">{{ row.created_at?.slice(0,10) }}</template>
      </el-table-column>
      <el-table-column label="操作" width="100" fixed="right">
        <template #default="{ row }">
          <el-button size="small" :type="row.is_active ? 'danger' : 'success'" plain @click="toggleActive(row)">
            {{ row.is_active ? '停用' : '启用' }}
          </el-button>
        </template>
      </el-table-column>
    </el-table>

    <el-dialog v-model="createVisible" title="新建用户" width="440px" class="dark-dialog">
      <el-form :model="createForm" label-width="80px" size="small">
        <el-form-item label="用户名"><el-input v-model="createForm.username" /></el-form-item>
        <el-form-item label="密码"><el-input v-model="createForm.password" type="password" show-password /></el-form-item>
        <el-form-item label="姓名"><el-input v-model="createForm.full_name" /></el-form-item>
        <el-form-item label="角色">
          <el-select v-model="createForm.role" style="width:100%">
            <el-option v-for="(l,v) in ROLE_CN" :key="v" :label="l" :value="v" />
          </el-select>
        </el-form-item>
        <el-form-item label="负责区域"><el-input v-model="createForm.district" /></el-form-item>
        <el-form-item label="手机号"><el-input v-model="createForm.phone" /></el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="createVisible = false">取消</el-button>
        <el-button type="primary" @click="submitCreate">创建</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<style scoped>
.users-page { color:#1a2c52; }
.page-header { display:flex; align-items:center; justify-content:space-between; margin-bottom:14px; }
.page-title { display:flex; align-items:center; gap:8px; }
.page-title h2 { font-size:20px; font-weight:700; color:#1a2c52; margin:0; }
.dark-table :deep(.el-table) { background:#fff !important; color:#1a2c52; }
.dark-table :deep(.el-table tr) { background:#fff !important; }
.dark-table :deep(.el-table th.el-table__cell) { background:#f8fafc !important; color:#6b7a99; border-color:#e8edf3; font-weight:600; font-size:12px; }
.dark-table :deep(.el-table td.el-table__cell) { border-color:#e8edf3; }
.dark-table :deep(.el-table--enable-row-hover .el-table__body tr:hover > td) { background:#f0f7ff !important; }
.dark-table :deep(.el-table__inner-wrapper::before) { background:#e8edf3; }
.dark-dialog :deep(.el-dialog) { border-radius:10px; }
.dark-dialog :deep(.el-dialog__header) { border-bottom:1px solid #e8edf3; padding-bottom:14px; }
.dark-dialog :deep(.el-dialog__title) { color:#1a2c52; font-weight:600; font-size:16px; }
.dark-dialog :deep(.el-form-item__label) { color:#4a5568; font-size:13px; }
</style>
