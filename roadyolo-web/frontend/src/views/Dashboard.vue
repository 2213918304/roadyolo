<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { use } from 'echarts/core'
import { CanvasRenderer } from 'echarts/renderers'
import { LineChart, BarChart, PieChart } from 'echarts/charts'
import { TitleComponent, TooltipComponent, GridComponent, LegendComponent } from 'echarts/components'
import VChart from 'vue-echarts'
import { statsApi, defectApi } from '@/api'

use([CanvasRenderer, LineChart, BarChart, PieChart, TitleComponent, TooltipComponent, GridComponent, LegendComponent])

const overview = ref<any>({})
const trend = ref<any[]>([])
const byType = ref<any[]>([])
const byDistrict = ref<any[]>([])
const recentDefects = ref<any[]>([])

const TYPE_LABELS: Record<string, string> = {
  'Transverse Patch': '横向修补', 'Longitudinal Patch': '纵向修补',
  'Transverse Crack': '横向裂缝', 'Longitudinal Crack': '纵向裂缝',
  'Manhole Cover': '井盖', 'Pothole': '坑洞', 'Alligator Crack': '龟裂',
}
const STATUS_LABEL: Record<string, string> = {
  pending: '待处理', assigned: '已派单', repairing: '维修中', repaired: '已修复', verified: '已验收',
}

const trendOption = ref<any>({})
const pieOption = ref<any>({})
const barOption = ref<any>({})

const TOOLTIP = { backgroundColor: '#fff', borderColor: '#e8edf3', textStyle: { color: '#1a2c52' }, extraCssText: 'box-shadow:0 4px 12px rgba(0,0,0,0.1)' }
const PIE_COLORS = ['#006EFF','#7b61ff','#fa8c16','#f5222d','#52c41a','#1677ff','#eb2f96']

function buildCharts() {
  trendOption.value = {
    backgroundColor: 'transparent',
    tooltip: { trigger: 'axis', ...TOOLTIP },
    grid: { left: 40, right: 20, top: 16, bottom: 28 },
    xAxis: { type: 'category', data: trend.value.map(d => d.date.slice(5)), axisLine: { lineStyle: { color: '#e8edf3' } }, axisLabel: { color: '#8898aa', fontSize: 11 }, axisTick: { show: false } },
    yAxis: { type: 'value', axisLabel: { color: '#8898aa', fontSize: 11 }, splitLine: { lineStyle: { color: '#f0f2f5' } } },
    series: [{ type: 'line', data: trend.value.map(d => d.count), smooth: true, symbol: 'circle', symbolSize: 5, lineStyle: { color: '#006EFF', width: 2 }, itemStyle: { color: '#006EFF' }, areaStyle: { color: { type: 'linear', x: 0, y: 0, x2: 0, y2: 1, colorStops: [{ offset: 0, color: 'rgba(0,110,255,0.15)' }, { offset: 1, color: 'rgba(0,110,255,0)' }] } } }],
  }

  pieOption.value = {
    backgroundColor: 'transparent',
    tooltip: { trigger: 'item', ...TOOLTIP, formatter: '{b}: {c} ({d}%)' },
    legend: { orient: 'vertical', right: 4, top: 'center', textStyle: { color: '#6b7a99', fontSize: 11 }, itemWidth: 10, itemHeight: 10 },
    series: [{
      type: 'pie', radius: ['42%', '66%'], center: ['36%', '50%'],
      label: { show: false },
      data: byType.value.map((d, i) => ({
        name: TYPE_LABELS[d.type] || d.type, value: d.count,
        itemStyle: { color: PIE_COLORS[i % 7] },
      })),
    }],
  }

  barOption.value = {
    backgroundColor: 'transparent',
    tooltip: { trigger: 'axis', ...TOOLTIP },
    grid: { left: 60, right: 16, top: 8, bottom: 20 },
    xAxis: { type: 'value', axisLabel: { color: '#8898aa', fontSize: 11 }, splitLine: { lineStyle: { color: '#f0f2f5' } } },
    yAxis: { type: 'category', data: byDistrict.value.map(d => d.district), axisLabel: { color: '#4a5568', fontSize: 11 }, axisLine: { lineStyle: { color: '#e8edf3' } }, axisTick: { show: false } },
    series: [{ type: 'bar', data: byDistrict.value.map(d => d.count), barMaxWidth: 16, itemStyle: { color: { type: 'linear', x: 0, y: 0, x2: 1, y2: 0, colorStops: [{ offset: 0, color: '#006EFF' }, { offset: 1, color: '#36b8ff' }] }, borderRadius: [0, 4, 4, 0] } }],
  }
}

onMounted(async () => {
  const [ov, tr, bt, bd, def] = await Promise.all([
    statsApi.overview(), statsApi.trend(14), statsApi.byType(), statsApi.byDistrict(),
    defectApi.list({ page: 1, page_size: 8 }),
  ])
  overview.value = ov as any
  trend.value = tr as any
  byType.value = bt as any
  byDistrict.value = (bd as any).slice(0, 7)
  recentDefects.value = (def as any).items || []
  buildCharts()
})

const statCards = [
  { key: 'total', label: '病害总数', icon: 'MapLocation', color: '#006EFF', bg: '#e8f0ff' },
  { key: 'today_new', label: '今日新增', icon: 'Plus', color: '#7b61ff', bg: '#f0eeff' },
  { key: 'pending', label: '待处理', icon: 'Clock', color: '#fa8c16', bg: '#fff7e6' },
  { key: 'repaired', label: '已修复', icon: 'CircleCheckFilled', color: '#52c41a', bg: '#f6ffed' },
  { key: 'critical', label: '紧急病害', icon: 'WarnTriangleFilled', color: '#f5222d', bg: '#fff1f0' },
  { key: 'active_tasks', label: '进行中工单', icon: 'List', color: '#1677ff', bg: '#e6f4ff' },
]

const severityColor: Record<string, string> = { critical: '#f5222d', high: '#fa8c16', medium: '#1677ff', low: '#52c41a' }
const statusColor: Record<string, string> = { pending: 'warning', assigned: 'primary', repairing: '', repaired: 'success', verified: 'success' }
</script>

<template>
  <div class="dashboard">
    <div class="page-header">
      <h2>监控大屏</h2>
      <span class="live-badge"><span class="dot"></span>实时监控中</span>
    </div>

    <div class="stat-cards">
      <div v-for="card in statCards" :key="card.key" class="stat-card" :style="{ '--accent': card.color, '--bg': card.bg }">
        <div class="stat-icon"><el-icon :size="22" :color="card.color"><component :is="card.icon" /></el-icon></div>
        <div class="stat-body">
          <div class="stat-value">{{ overview[card.key] ?? '-' }}</div>
          <div class="stat-label">{{ card.label }}</div>
        </div>
        <div class="stat-glow"></div>
      </div>
    </div>

    <div class="charts-row">
      <div class="chart-card wide">
        <div class="card-title">近14日病害新增趋势</div>
        <v-chart :option="trendOption" style="height:200px" autoresize />
      </div>
      <div class="chart-card">
        <div class="card-title">病害类型分布</div>
        <v-chart :option="pieOption" style="height:200px" autoresize />
      </div>
    </div>

    <div class="charts-row">
      <div class="chart-card">
        <div class="card-title">各区病害排名</div>
        <v-chart :option="barOption" style="height:220px" autoresize />
      </div>
      <div class="chart-card wide">
        <div class="card-title">最新病害记录</div>
        <el-table :data="recentDefects" style="background:transparent" class="dark-table" size="small">
          <el-table-column prop="id" label="ID" width="60" />
          <el-table-column label="类型" width="120">
            <template #default="{ row }">{{ TYPE_LABELS[row.defect_type] || row.defect_type }}</template>
          </el-table-column>
          <el-table-column label="严重程度" width="90">
            <template #default="{ row }">
              <el-tag :style="{ color: severityColor[row.severity], borderColor: severityColor[row.severity], background: 'transparent' }" size="small">
                {{ { critical: '紧急', high: '高', medium: '中', low: '低' }[row.severity] }}
              </el-tag>
            </template>
          </el-table-column>
          <el-table-column label="状态" width="90">
            <template #default="{ row }">
              <el-tag :type="statusColor[row.status] as any" size="small">{{ STATUS_LABEL[row.status] }}</el-tag>
            </template>
          </el-table-column>
          <el-table-column prop="district" label="区域" />
          <el-table-column label="时间">
            <template #default="{ row }">{{ row.created_at?.slice(0, 10) }}</template>
          </el-table-column>
        </el-table>
      </div>
    </div>
  </div>
</template>

<style scoped>
.dashboard { color: #1a2c52; }
.page-header { display: flex; align-items: center; justify-content: space-between; margin-bottom: 16px; }
.page-header h2 { font-size: 20px; font-weight: 700; color: #1a2c52; margin: 0; }
.live-badge { display: flex; align-items: center; gap: 6px; color: #52c41a; font-size: 13px; }
.dot { width: 7px; height: 7px; background: #52c41a; border-radius: 50%; box-shadow: 0 0 6px #52c41a; animation: pulse 1.5s infinite; }
@keyframes pulse { 0%,100% { opacity:1; } 50% { opacity:0.4; } }

.stat-cards { display: grid; grid-template-columns: repeat(6, 1fr); gap: 12px; margin-bottom: 16px; }
.stat-card {
  background: #fff; border: 1px solid #e8edf3;
  border-radius: 8px; padding: 16px 14px; display: flex; align-items: center; gap: 12px;
  position: relative; overflow: hidden; cursor: default;
  transition: box-shadow 0.2s, transform 0.2s;
}
.stat-card:hover { box-shadow: 0 4px 16px rgba(0,110,255,0.1); transform: translateY(-2px); }
.stat-glow { position:absolute; right:-10px; top:-10px; width:60px; height:60px; background:radial-gradient(circle, var(--accent) 0%, transparent 70%); opacity:0.12; }
.stat-icon { font-size: 24px; width:44px; height:44px; border-radius:8px; background:var(--bg); display:flex; align-items:center; justify-content:center; flex-shrink:0; }
.stat-value { font-size: 24px; font-weight: 700; color: var(--accent); line-height: 1; }
.stat-label { font-size: 12px; color: #8898aa; margin-top: 4px; }

.charts-row { display: grid; grid-template-columns: 2fr 1fr; gap: 12px; margin-bottom: 12px; }
.charts-row:last-child { grid-template-columns: 1fr 2fr; }
.chart-card { background: #fff; border: 1px solid #e8edf3; border-radius: 8px; padding: 16px; }
.card-title { font-size: 13px; color: #4a5568; margin-bottom: 10px; font-weight: 600; }

.dark-table :deep(.el-table) { background: transparent !important; color: #1a2c52; }
.dark-table :deep(.el-table tr) { background: transparent !important; }
.dark-table :deep(.el-table th) { background: #f8fafc !important; color: #6b7a99; border-color: #e8edf3; font-weight: 600; }
.dark-table :deep(.el-table td) { border-color: #e8edf3; }
.dark-table :deep(.el-table--enable-row-hover .el-table__body tr:hover > td) { background: #f0f6ff !important; }
</style>
