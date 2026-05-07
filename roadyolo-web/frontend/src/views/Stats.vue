<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { use } from 'echarts/core'
import { CanvasRenderer } from 'echarts/renderers'
import { LineChart, BarChart, PieChart, GaugeChart } from 'echarts/charts'
import { TitleComponent, TooltipComponent, GridComponent, LegendComponent } from 'echarts/components'
import VChart from 'vue-echarts'
import { statsApi } from '@/api'

use([CanvasRenderer, LineChart, BarChart, PieChart, GaugeChart, TitleComponent, TooltipComponent, GridComponent, LegendComponent])

const overview = ref<any>({})
const efficiency = ref<any>({})
const trendOption = ref<any>({})
const typeOption = ref<any>({})
const districtOption = ref<any>({})
const statusOption = ref<any>({})

const TYPE_CN: Record<string, string> = {
  'Transverse Patch':'横向修补','Longitudinal Patch':'纵向修补',
  'Transverse Crack':'横向裂缝','Longitudinal Crack':'纵向裂缝',
  'Manhole Cover':'井盖','Pothole':'坑洞','Alligator Crack':'龟裂',
}
const PIE_COLORS = ['#006EFF','#7b61ff','#fa8c16','#f5222d','#52c41a','#1677ff','#eb2f96']

onMounted(async () => {
  const [ov, tr30, bt, bd, eff] = await Promise.all([
    statsApi.overview(), statsApi.trend(30), statsApi.byType(), statsApi.byDistrict(), statsApi.repairEfficiency()
  ])
  overview.value = ov as any
  efficiency.value = eff as any

  trendOption.value = {
    backgroundColor: 'transparent',
    tooltip: { trigger:'axis', backgroundColor:'#fff', borderColor:'#e8edf3', textStyle:{color:'#1a2c52'}, extraCssText:'box-shadow:0 4px 12px rgba(0,0,0,0.1)' },
    grid: { left:40, right:20, top:20, bottom:30 },
    xAxis: { type:'category', data:((tr30 as unknown) as any[]).map(d=>d.date.slice(5)), axisLabel:{color:'#8898aa',fontSize:11}, axisLine:{lineStyle:{color:'#e8edf3'}} },
    yAxis: { type:'value', axisLabel:{color:'#8898aa',fontSize:11}, splitLine:{lineStyle:{color:'#f0f2f5'}} },
    series: [{
      type:'line', data:((tr30 as unknown) as any[]).map(d=>d.count), smooth:true, symbol:'circle', symbolSize:5,
      lineStyle:{color:'#006EFF',width:2}, itemStyle:{color:'#006EFF'},
      areaStyle:{color:{type:'linear',x:0,y:0,x2:0,y2:1,colorStops:[{offset:0,color:'rgba(0,110,255,0.15)'},{offset:1,color:'rgba(0,110,255,0)'}]}}
    }],
  }

  typeOption.value = {
    backgroundColor: 'transparent',
    tooltip: { trigger:'item', backgroundColor:'#fff', borderColor:'#e8edf3', textStyle:{color:'#1a2c52'}, extraCssText:'box-shadow:0 4px 12px rgba(0,0,0,0.1)', formatter:'{b}: {c} ({d}%)' },
    legend: { orient:'vertical', right:0, top:'center', textStyle:{color:'#6b7a99',fontSize:11} },
    series: [{
      type:'pie', radius:['42%','68%'], center:['38%','50%'], label:{show:false},
      data:((bt as unknown) as any[]).map((d,i)=>({ name:TYPE_CN[d.type]||d.type, value:d.count, itemStyle:{color:PIE_COLORS[i%7]} }))
    }],
  }

  const distData = ((bd as unknown) as any[]).slice(0,8)
  districtOption.value = {
    backgroundColor:'transparent',
    tooltip:{trigger:'axis',backgroundColor:'#fff',borderColor:'#e8edf3',textStyle:{color:'#1a2c52'},extraCssText:'box-shadow:0 4px 12px rgba(0,0,0,0.1)'},
    grid:{left:70,right:20,top:10,bottom:20},
    xAxis:{type:'value',axisLabel:{color:'#8898aa',fontSize:11},splitLine:{lineStyle:{color:'#f0f2f5'}}},
    yAxis:{type:'category',data:distData.map(d=>d.district),axisLabel:{color:'#4a5568',fontSize:11},axisLine:{lineStyle:{color:'#e8edf3'}}},
    series:[{
      type:'bar', data:distData.map(d=>d.count), barMaxWidth:20,
      itemStyle:{color:{type:'linear',x:0,y:0,x2:1,y2:0,colorStops:[{offset:0,color:'#0050ff'},{offset:1,color:'#00c8ff'}]},borderRadius:[0,4,4,0]}
    }],
  }

  const ov2 = ov as any
  statusOption.value = {
    backgroundColor:'transparent',
    tooltip:{trigger:'item',backgroundColor:'#fff',borderColor:'#e8edf3',textStyle:{color:'#1a2c52'},extraCssText:'box-shadow:0 4px 12px rgba(0,0,0,0.1)',formatter:'{b}: {c} ({d}%)'},
    series:[{
      type:'pie', radius:['50%','70%'], center:['50%','55%'], label:{show:true,color:'#4a5568',fontSize:11},
      data:[
        {name:'待处理',value:ov2.pending,itemStyle:{color:'#fa8c16'}},
        {name:'维修中',value:ov2.repairing||0,itemStyle:{color:'#1677ff'}},
        {name:'已修复',value:ov2.repaired,itemStyle:{color:'#52c41a'}},
      ]
    }],
  }
})
</script>

<template>
  <div class="stats-page">
    <div class="page-header">
      <div class="page-title">
        <el-icon color="#006EFF"><DataAnalysis /></el-icon>
        <h2>统计报告</h2>
      </div>
    </div>

    <div class="kpi-row">
      <div class="kpi-card">
        <div class="kpi-num" style="color:#006EFF">{{ overview.total ?? '-' }}</div>
        <div class="kpi-label">病害总计</div>
      </div>
      <div class="kpi-card">
        <div class="kpi-num" style="color:#06d6a0">{{ overview.repaired ?? '-' }}</div>
        <div class="kpi-label">已修复</div>
      </div>
      <div class="kpi-card">
        <div class="kpi-num" style="color:#fa8c16">{{ overview.pending ?? '-' }}</div>
        <div class="kpi-label">待处理</div>
      </div>
      <div class="kpi-card">
        <div class="kpi-num" style="color:#f5222d">{{ overview.critical ?? '-' }}</div>
        <div class="kpi-label">紧急病害</div>
      </div>
      <div class="kpi-card">
        <div class="kpi-num" style="color:#7b61ff; font-variant-numeric:tabular-nums">{{ efficiency.avg_hours ?? '-' }}<span style="font-size:14px"> h</span></div>
        <div class="kpi-label">平均修复时长</div>
      </div>
      <div class="kpi-card">
        <div class="kpi-num" style="color:#1677ff">
          {{ overview.total ? Math.round(((overview.repaired || 0) / overview.total) * 100) : 0 }}<span style="font-size:14px">%</span>
        </div>
        <div class="kpi-label">修复率</div>
      </div>
    </div>

    <div class="chart-row">
      <div class="chart-box full">
        <div class="chart-title">近30日病害新增趋势</div>
        <v-chart :option="trendOption" style="height:220px" autoresize />
      </div>
    </div>

    <div class="chart-row three">
      <div class="chart-box">
        <div class="chart-title">病害类型分布</div>
        <v-chart :option="typeOption" style="height:240px" autoresize />
      </div>
      <div class="chart-box">
        <div class="chart-title">各区病害数量</div>
        <v-chart :option="districtOption" style="height:240px" autoresize />
      </div>
      <div class="chart-box">
        <div class="chart-title">处理状态占比</div>
        <v-chart :option="statusOption" style="height:240px" autoresize />
      </div>
    </div>
  </div>
</template>

<style scoped>
.stats-page { color:#1a2c52; }
.page-header { display:flex; align-items:center; justify-content:space-between; margin-bottom:14px; }
.page-title { display:flex; align-items:center; gap:8px; }
.page-title h2 { font-size:20px; font-weight:700; color:#1a2c52; margin:0; }
.kpi-row { display:grid; grid-template-columns:repeat(6,1fr); gap:12px; margin-bottom:16px; }
.kpi-card {
  background:#fff; border:1px solid #e8edf3; border-radius:8px;
  padding:18px 16px; text-align:center; transition:box-shadow 0.2s, transform 0.2s;
  position:relative; overflow:hidden;
}
.kpi-card:hover { box-shadow:0 4px 16px rgba(0,110,255,0.1); transform:translateY(-2px); }
.kpi-num { font-size:28px; font-weight:700; line-height:1; }
.kpi-label { font-size:12px; color:#8898aa; margin-top:6px; }
.chart-row { display:grid; gap:12px; margin-bottom:12px; }
.chart-row.three { grid-template-columns:repeat(3,1fr); }
.chart-box {
  background:#fff; border:1px solid #e8edf3; border-radius:8px; padding:16px;
  transition:box-shadow 0.2s;
}
.chart-box:hover { box-shadow:0 2px 12px rgba(0,110,255,0.07); }
.chart-title { font-size:13px; color:#1a2c52; margin-bottom:10px; font-weight:600; }
</style>
