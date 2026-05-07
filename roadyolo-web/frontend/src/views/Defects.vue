<script setup lang="ts">
import { ref, onMounted, reactive } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { defectApi } from '@/api'

const defects = ref<any[]>([])
const total = ref(0)
const loading = ref(false)
const page = ref(1)
const pageSize = ref(20)
const selectedDefect = ref<any>(null)
const drawerVisible = ref(false)
const filterForm = reactive({ status: '', defect_type: '', severity: '', district: '' })

const TYPE_CN: Record<string, string> = {
  'Transverse Patch': '横向修补','Longitudinal Patch': '纵向修补',
  'Transverse Crack': '横向裂缝','Longitudinal Crack': '纵向裂缝',
  'Manhole Cover': '井盖','Pothole': '坑洞','Alligator Crack': '龟裂',
}
const STATUS_CN: Record<string, string> = { pending:'待处理',assigned:'已派单',repairing:'维修中',repaired:'已修复',verified:'已验收' }
const SEV_CN: Record<string, string> = { critical:'紧急',high:'高',medium:'中',low:'低' }
const SEV_COLOR: Record<string, string> = { critical:'#ef476f',high:'#ffd166',medium:'#00c8ff',low:'#06d6a0' }
const STATUS_TYPE: Record<string, string> = { pending:'warning',assigned:'primary',repairing:'',repaired:'success',verified:'success' }

const loadError = ref('')

async function load() {
  loading.value = true
  loadError.value = ''
  try {
    const params: any = { page: page.value, page_size: pageSize.value }
    Object.entries(filterForm).forEach(([k, v]) => { if (v) params[k] = v })
    const res: any = await defectApi.list(params)
    defects.value = res.items || []
    total.value = res.total || 0
  } catch (e: any) {
    loadError.value = String(e)
    ElMessage.error('加载失败：' + e)
  } finally { loading.value = false }
}

async function updateStatus(row: any, status: string) {
  await defectApi.update(row.id, { status })
  ElMessage.success('状态已更新')
  load()
}

async function deleteDefect(row: any) {
  await ElMessageBox.confirm(`确认删除病害 #${row.id}？`, '警告', { type: 'warning' })
  await defectApi.delete(row.id)
  ElMessage.success('已删除')
  load()
}

function openDetail(row: any) {
  selectedDefect.value = row
  drawerVisible.value = true
}

onMounted(load)
</script>

<template>
  <div class="defects-page">
    <div class="page-header">
      <h2>病害管理</h2>
      <el-button type="primary" size="small" @click="load"><el-icon><Refresh /></el-icon> 刷新</el-button>
    </div>

    <div class="filter-bar">
      <el-select v-model="filterForm.status" placeholder="状态" clearable size="small" style="width:110px" @change="load">
        <el-option v-for="(l,v) in STATUS_CN" :key="v" :label="l" :value="v" />
      </el-select>
      <el-select v-model="filterForm.severity" placeholder="严重程度" clearable size="small" style="width:110px" @change="load">
        <el-option v-for="(l,v) in SEV_CN" :key="v" :label="l" :value="v" />
      </el-select>
      <el-select v-model="filterForm.defect_type" placeholder="病害类型" clearable size="small" style="width:130px" @change="load">
        <el-option v-for="(l,v) in TYPE_CN" :key="v" :label="l" :value="v" />
      </el-select>
      <el-input v-model="filterForm.district" placeholder="区域" clearable size="small" style="width:100px" @change="load" />
      <el-tag type="info">共 {{ total }} 条</el-tag>
    </div>

    <el-alert v-if="loadError" :title="'数据加载失败：' + loadError" type="error" show-icon closable style="margin-bottom:10px" />

    <el-table :data="defects" v-loading="loading" class="dark-table" style="width:100%" @row-click="openDetail">
      <el-table-column prop="id" label="ID" width="65" />
      <el-table-column label="类型" width="120">
        <template #default="{ row }">{{ TYPE_CN[row.defect_type] || row.defect_type }}</template>
      </el-table-column>
      <el-table-column label="严重程度" width="90">
        <template #default="{ row }">
          <el-tag :style="{ color: SEV_COLOR[row.severity], borderColor: SEV_COLOR[row.severity], background:'transparent' }" size="small">
            {{ SEV_CN[row.severity] }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column label="状态" width="90">
        <template #default="{ row }">
          <el-tag :type="STATUS_TYPE[row.status] as any" size="small">{{ STATUS_CN[row.status] }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column prop="district" label="区域" width="90" />
      <el-table-column label="置信度" width="120">
        <template #default="{ row }">
          <el-progress v-if="row.confidence" :percentage="Math.round(row.confidence*100)" :stroke-width="5" color="#00c8ff" />
        </template>
      </el-table-column>
      <el-table-column prop="address" label="地址" show-overflow-tooltip />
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
          <el-button size="small" type="danger" plain @click.stop="deleteDefect(row)" style="margin-left:6px">删除</el-button>
        </template>
      </el-table-column>
    </el-table>

    <el-pagination
      v-model:current-page="page" v-model:page-size="pageSize"
      :total="total" :page-sizes="[10,20,50]" layout="total, sizes, prev, pager, next"
      style="margin-top:12px;justify-content:flex-end" @change="load"
    />

    <el-drawer v-model="drawerVisible" title="病害详情" size="420px" class="dark-drawer">
      <template v-if="selectedDefect">
        <img v-if="selectedDefect.annotated_image_path" :src="selectedDefect.annotated_image_path" style="width:100%;border-radius:8px;margin-bottom:16px" />
        <el-descriptions :column="1" border size="small" class="dark-desc">
          <el-descriptions-item label="ID">{{ selectedDefect.id }}</el-descriptions-item>
          <el-descriptions-item label="类型">{{ TYPE_CN[selectedDefect.defect_type] }}</el-descriptions-item>
          <el-descriptions-item label="状态"><el-tag :type="STATUS_TYPE[selectedDefect.status] as any" size="small">{{ STATUS_CN[selectedDefect.status] }}</el-tag></el-descriptions-item>
          <el-descriptions-item label="严重程度">{{ SEV_CN[selectedDefect.severity] }}</el-descriptions-item>
          <el-descriptions-item label="区域">{{ selectedDefect.district }}</el-descriptions-item>
          <el-descriptions-item label="地址">{{ selectedDefect.address }}</el-descriptions-item>
          <el-descriptions-item label="坐标">{{ selectedDefect.latitude }}, {{ selectedDefect.longitude }}</el-descriptions-item>
          <el-descriptions-item label="置信度">{{ selectedDefect.confidence }}</el-descriptions-item>
          <el-descriptions-item label="来源">{{ selectedDefect.source }}</el-descriptions-item>
          <el-descriptions-item label="描述">{{ selectedDefect.description }}</el-descriptions-item>
          <el-descriptions-item label="创建时间">{{ selectedDefect.created_at }}</el-descriptions-item>
          <el-descriptions-item label="修复时间">{{ selectedDefect.repaired_at || '-' }}</el-descriptions-item>
        </el-descriptions>
        <img v-if="selectedDefect.repair_image_path" :src="selectedDefect.repair_image_path" style="width:100%;border-radius:8px;margin-top:12px" />
        <p v-if="selectedDefect.repair_notes" style="color:#6b7a99;font-size:13px;margin-top:8px;background:#f8fafc;border-radius:6px;padding:8px 10px;">{{ selectedDefect.repair_notes }}</p>
      </template>
    </el-drawer>
  </div>
</template>

<style scoped>
.defects-page { color: #1a2c52; }
.page-header { display:flex; align-items:center; justify-content:space-between; margin-bottom:14px; }
.page-header h2 { font-size:20px; font-weight:700; color:#1a2c52; margin:0; }
.filter-bar {
  display:flex; gap:10px; align-items:center; margin-bottom:12px;
  flex-wrap:wrap; background:#fff; border:1px solid #e8edf3;
  border-radius:8px; padding:12px 16px;
}
/* 表格 */
.dark-table :deep(.el-table) { background:#fff !important; color:#1a2c52; border-radius:8px; }
.dark-table :deep(.el-table tr) { background:#fff !important; }
.dark-table :deep(.el-table th.el-table__cell) { background:#f8fafc !important; color:#6b7a99; border-color:#e8edf3; font-weight:600; font-size:12px; }
.dark-table :deep(.el-table td.el-table__cell) { border-color:#e8edf3; cursor:pointer; }
.dark-table :deep(.el-table--enable-row-hover .el-table__body tr:hover > td) { background:#f0f7ff !important; }
.dark-table :deep(.el-table__inner-wrapper::before) { background:#e8edf3; }
/* 抽屉 */
.dark-drawer :deep(.el-drawer) { background:#fff; }
.dark-drawer :deep(.el-drawer__header) { color:#1a2c52; font-weight:600; font-size:15px; border-bottom:1px solid #e8edf3; padding-bottom:12px; margin-bottom:0; }
.dark-drawer :deep(.el-drawer__body) { padding:16px 20px; }
/* 描述列表 */
.dark-desc :deep(.el-descriptions__label) { color:#6b7a99; background:#f8fafc; font-size:12px; }
.dark-desc :deep(.el-descriptions__content) { color:#1a2c52; font-size:13px; }
.dark-desc :deep(.el-descriptions__cell) { border-color:#e8edf3; }
</style>
