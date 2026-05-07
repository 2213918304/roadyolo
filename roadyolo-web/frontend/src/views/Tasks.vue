<script setup lang="ts">
import { ref, onMounted, reactive } from 'vue'
import { ElMessage } from 'element-plus'
import { taskApi, userApi, defectApi } from '@/api'
import { useAuthStore } from '@/stores/auth'

const auth = useAuthStore()
const tasks = ref<any[]>([])
const total = ref(0)
const loading = ref(false)
const page = ref(1)
const workers = ref<any[]>([])
const defects = ref<any[]>([])
const createVisible = ref(false)
const createForm = reactive({ title: '', description: '', task_type: 'repair', defect_id: null as number | null, assignee_id: null as number | null, district: '' })

const STATUS_CN: Record<string, string> = { pending:'待接受',accepted:'已接受',in_progress:'进行中',completed:'已完成',cancelled:'已取消' }
const STATUS_TYPE: Record<string, string> = { pending:'warning',accepted:'primary',in_progress:'',completed:'success',cancelled:'info' }
const TYPE_CN: Record<string, string> = { inspection:'巡查',repair:'维修' }

async function load() {
  loading.value = true
  try {
    const res: any = await taskApi.list({ page: page.value, page_size: 20 })
    tasks.value = res.items || []
    total.value = res.total || 0
  } finally { loading.value = false }
}

async function updateStatus(row: any, status: string) {
  await taskApi.update(row.id, { status })
  ElMessage.success('状态已更新')
  load()
}

async function openCreate() {
  createVisible.value = true
  const [w, d] = await Promise.all([userApi.workers(), defectApi.list({ status: 'pending', page_size: 50 })])
  workers.value = w as any
  defects.value = ((d as any).items || [])
}

async function submitCreate() {
  await taskApi.create(createForm)
  ElMessage.success('工单已创建')
  createVisible.value = false
  Object.assign(createForm, { title: '', description: '', task_type: 'repair', defect_id: null, assignee_id: null, district: '' })
  load()
}

onMounted(load)
</script>

<template>
  <div class="tasks-page">
    <div class="page-header">
      <div class="page-title">
        <el-icon color="#006EFF"><List /></el-icon>
        <h2>任务工单</h2>
        <el-tag type="info" size="small">共 {{ total }} 条</el-tag>
      </div>
      <div style="display:flex;gap:8px">
        <el-button type="primary" size="small" @click="openCreate" v-if="auth.isAdmin">
          <el-icon><Plus /></el-icon> 新建工单
        </el-button>
        <el-button size="small" @click="load"><el-icon><Refresh /></el-icon></el-button>
      </div>
    </div>

    <el-table :data="tasks" v-loading="loading" class="dark-table" style="width:100%">
      <el-table-column prop="id" label="ID" width="65" />
      <el-table-column prop="title" label="标题" show-overflow-tooltip />
      <el-table-column label="类型" width="80">
        <template #default="{ row }">
          <el-tag size="small" :type="row.task_type === 'repair' ? 'warning' : 'primary'">{{ TYPE_CN[row.task_type] }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="状态" width="90">
        <template #default="{ row }">
          <el-tag :type="STATUS_TYPE[row.status] as any" size="small">{{ STATUS_CN[row.status] }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column prop="district" label="区域" width="90" />
      <el-table-column label="截止时间" width="110">
        <template #default="{ row }">{{ row.deadline?.slice(0,10) || '-' }}</template>
      </el-table-column>
      <el-table-column label="完成时间" width="110">
        <template #default="{ row }">{{ row.completed_at?.slice(0,10) || '-' }}</template>
      </el-table-column>
      <el-table-column label="创建时间" width="110">
        <template #default="{ row }">{{ row.created_at?.slice(0,10) }}</template>
      </el-table-column>
      <el-table-column label="操作" width="200" fixed="right">
        <template #default="{ row }">
          <el-dropdown size="small" @command="(cmd: string) => updateStatus(row, cmd)">
            <el-button size="small" plain>更新状态 <el-icon><ArrowDown /></el-icon></el-button>
            <template #dropdown>
              <el-dropdown-menu>
                <el-dropdown-item v-for="(l,v) in STATUS_CN" :key="v" :command="v">{{ l }}</el-dropdown-item>
              </el-dropdown-menu>
            </template>
          </el-dropdown>
        </template>
      </el-table-column>
    </el-table>

    <el-pagination v-model:current-page="page" :total="total" :page-size="20" layout="total, prev, pager, next" style="margin-top:12px;justify-content:flex-end" @current-change="load" />

    <el-dialog v-model="createVisible" title="新建工单" width="480px" class="dark-dialog">
      <el-form :model="createForm" label-width="80px" size="small">
        <el-form-item label="标题"><el-input v-model="createForm.title" /></el-form-item>
        <el-form-item label="描述"><el-input v-model="createForm.description" type="textarea" :rows="2" /></el-form-item>
        <el-form-item label="类型">
          <el-select v-model="createForm.task_type" style="width:100%">
            <el-option label="维修工单" value="repair" />
            <el-option label="巡查任务" value="inspection" />
          </el-select>
        </el-form-item>
        <el-form-item label="关联病害">
          <el-select v-model="createForm.defect_id" placeholder="选择病害" clearable style="width:100%">
            <el-option v-for="d in defects" :key="d.id" :label="`#${d.id} ${d.defect_type} - ${d.district || '未知区域'}`" :value="d.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="指派给">
          <el-select v-model="createForm.assignee_id" placeholder="选择维修工" clearable style="width:100%">
            <el-option v-for="w in workers" :key="w.id" :label="w.full_name || w.username" :value="w.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="区域"><el-input v-model="createForm.district" /></el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="createVisible = false">取消</el-button>
        <el-button type="primary" @click="submitCreate">创建</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<style scoped>
.tasks-page { color: #1a2c52; }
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
:deep(.el-pagination) { justify-content:flex-end; margin-top:12px; }
</style>
