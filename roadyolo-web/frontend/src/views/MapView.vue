<script setup lang="ts">
import { ref, computed, onMounted, onUnmounted } from 'vue'
import { defectApi } from '@/api'

const AMAP_KEY = '2d5e5942cbd73d1695d3c99e7360a9c9'
const AMAP_SEC = '7d575b5ac9c323ca3112f1b06922569b'

const mapContainer = ref<HTMLDivElement | null>(null)
const allDefects = ref<any[]>([])
const selectedDefect = ref<any>(null)
const mapLayer = ref<'marker' | 'heatmap'>('marker')
const statusFilter = ref('')
const searchText = ref('')
const loading = ref(false)

let map: any = null
let heatmap: any = null
let markerMap: Map<number, any> = new Map()  // id -> AMap.Marker
let cluster: any = null
let pulseMarker: any = null  // 高亮光晕标记

const TYPE_CN: Record<string, string> = {
  'Transverse Patch': '横向修补', 'Longitudinal Patch': '纵向修补',
  'Transverse Crack': '横向裂缝', 'Longitudinal Crack': '纵向裂缝',
  'Manhole Cover': '井盖', 'Pothole': '坑洞', 'Alligator Crack': '龟裂',
}
const SEV_COLOR: Record<string, string> = { critical: '#f5222d', high: '#fa8c16', medium: '#1677ff', low: '#52c41a' }
const SEV_CN: Record<string, string> = { critical: '紧急', high: '高危', medium: '中等', low: '轻微' }
const SEV_TYPE: Record<string, string> = { critical: 'danger', high: 'warning', medium: 'primary', low: 'success' }
const STATUS_CN: Record<string, string> = { pending: '待处理', assigned: '已派单', repairing: '维修中', repaired: '已修复', verified: '已验收' }
const STATUS_TYPE: Record<string, string> = { pending: 'warning', assigned: 'primary', repairing: '', repaired: 'success', verified: 'success' }

// 左侧列表过滤
const filteredDefects = computed(() => {
  let list = allDefects.value
  if (statusFilter.value) list = list.filter(d => d.status === statusFilter.value)
  if (searchText.value) {
    const kw = searchText.value.toLowerCase()
    list = list.filter(d =>
      (d.district || '').includes(kw) ||
      (d.address || '').toLowerCase().includes(kw) ||
      (TYPE_CN[d.defect_type] || d.defect_type || '').includes(kw)
    )
  }
  return list
})

// 标记 pin HTML
function pinHTML(color: string, label: string, active = false) {
  const border = active ? '3px solid #1a2c52' : '2px solid #fff'
  const size = active ? '44px' : '36px'
  const offset = active ? '-22px' : '-18px'
  return `
    <div style="display:flex;flex-direction:column;align-items:center;cursor:pointer;">
      <div style="
        background:${color};color:#fff;border-radius:6px;
        padding:3px 7px;font-size:11px;font-weight:600;
        border:${border};box-shadow:0 2px 8px rgba(0,0,0,0.2);
        white-space:nowrap;line-height:1.4;
      ">${label}</div>
      <div style="
        width:0;height:0;
        border-left:6px solid transparent;
        border-right:6px solid transparent;
        border-top:8px solid ${color};
        margin-top:-1px;
      "></div>
    </div>`
}

function loadAMap(): Promise<void> {
  return new Promise((resolve) => {
    if ((window as any).AMap) { resolve(); return }
    ;(window as any)._AMapSecurityConfig = { securityJsCode: AMAP_SEC }
    const script = document.createElement('script')
    script.src = `https://webapi.amap.com/maps?v=2.0&key=${AMAP_KEY}&plugin=AMap.HeatMap,AMap.MarkerClusterer,AMap.Scale,AMap.ToolBar`
    script.onload = () => resolve()
    document.head.appendChild(script)
  })
}

async function initMap() {
  await loadAMap()
  const AMap = (window as any).AMap
  map = new AMap.Map(mapContainer.value, {
    zoom: 11,
    center: [121.614, 38.914],
    mapStyle: 'amap://styles/normal',
  })
  map.addControl(new AMap.Scale())
  map.addControl(new AMap.ToolBar({ position: { right: '10px', top: '80px' } }))
  heatmap = new AMap.HeatMap(map, {
    radius: 28, opacity: [0, 0.85],
    gradient: { 0.3: '#52c41a', 0.6: '#1677ff', 0.8: '#fa8c16', 1.0: '#f5222d' },
  })
  await loadDefects()
}

async function loadDefects() {
  loading.value = true
  try {
    const data = (await defectApi.map() as unknown) as any[]
    allDefects.value = data
    renderMarkers()
  } finally {
    loading.value = false
  }
}

function renderMarkers() {
  // 清除旧标记
  markerMap.forEach(m => m.setMap(null))
  markerMap.clear()
  cluster?.setMap(null)
  heatmap?.setDataSet({ data: [] })

  const AMap = (window as any).AMap
  if (!AMap) return

  if (mapLayer.value === 'heatmap') {
    heatmap?.setDataSet({
      data: allDefects.value.map(d => ({ lng: d.longitude, lat: d.latitude, count: 1 })),
      max: 10,
    })
    return
  }

  const newMarkers: any[] = []
  allDefects.value.forEach(d => {
    const color = SEV_COLOR[d.severity] || '#1677ff'
    const label = TYPE_CN[d.defect_type] || d.defect_type || '病害'
    const marker = new AMap.Marker({
      position: [d.longitude, d.latitude],
      content: pinHTML(color, label),
      offset: new AMap.Pixel(-18, -46),
    })
    marker.on('click', () => selectDefect(d))
    markerMap.set(d.id, marker)
    newMarkers.push(marker)
  })

  if (AMap.MarkerClusterer && newMarkers.length) {
    cluster = new AMap.MarkerClusterer(map, newMarkers, {
      gridSize: 80,
      renderClusterMarker: (ctx: any) => {
        ctx.marker.setContent(`
          <div style="background:#006EFF;color:#fff;border-radius:50%;
            width:40px;height:40px;display:flex;align-items:center;justify-content:center;
            font-weight:700;font-size:14px;border:3px solid #fff;
            box-shadow:0 3px 10px rgba(0,110,255,0.45)">${ctx.count}</div>`)
        ctx.marker.setOffset(new AMap.Pixel(-20, -20))
      },
    })
  } else {
    newMarkers.forEach(m => m.setMap(map))
  }
}

function removePulse() {
  if (pulseMarker) { pulseMarker.setMap(null); pulseMarker = null }
}

function addPulse(d: any) {
  const AMap = (window as any).AMap
  removePulse()
  const color = SEV_COLOR[d.severity] || '#1677ff'
  pulseMarker = new AMap.Marker({
    position: [d.longitude, d.latitude],
    content: `<div style="
      width:40px;height:40px;border-radius:50%;
      border:3px solid ${color};
      background:${color}33;
      box-shadow:0 0 0 6px ${color}22;
      animation:map-pulse 1.4s ease-out infinite;
      position:relative;
    "></div>`,
    offset: new AMap.Pixel(-20, -20),
    zIndex: 200,
  })
  pulseMarker.setMap(map)
}

function selectDefect(d: any) {
  const AMap = (window as any).AMap
  // 恢复旧标记样式
  if (selectedDefect.value) {
    const old = markerMap.get(selectedDefect.value.id)
    if (old) {
      const c = SEV_COLOR[selectedDefect.value.severity] || '#1677ff'
      const l = TYPE_CN[selectedDefect.value.defect_type] || selectedDefect.value.defect_type
      old.setContent(pinHTML(c, l, false))
      old.setOffset(new AMap.Pixel(-18, -46))
    }
  }
  selectedDefect.value = d

  // 销毁聚合器，让所有标记直接上图（避免被聚合遮挡）
  if (cluster) {
    cluster.setMap(null)
    cluster = null
    markerMap.forEach(m => m.setMap(map))
  }

  // 激活 pin 高亮
  const marker = markerMap.get(d.id)
  if (marker) {
    const c = SEV_COLOR[d.severity] || '#1677ff'
    const l = TYPE_CN[d.defect_type] || d.defect_type
    marker.setContent(pinHTML(c, l, true))
    marker.setOffset(new AMap.Pixel(-22, -52))
    marker.setzIndex(300)
  }

  // 原子飞行：zoom 16 + 居中，完成后加光晕
  addPulse(d)
  map.setZoomAndCenter(16, [d.longitude, d.latitude], false, 400)
}

// 从列表点击 → 飞行到标记
function flyTo(d: any) {
  selectDefect(d)
}

function toggleLayer() {
  mapLayer.value = mapLayer.value === 'marker' ? 'heatmap' : 'marker'
  renderMarkers()
}

onMounted(initMap)
onUnmounted(() => { map?.destroy() })
</script>

<template>
  <div class="map-page">
    <!-- 顶部控制栏 -->
    <div class="map-controls">
      <div class="controls-left">
        <el-icon color="#006EFF"><MapLocation /></el-icon>
        <h2>地图监控</h2>
        <el-tag type="info" size="small">
          <template v-if="loading"><el-icon class="spin"><Loading /></el-icon></template>
          {{ allDefects.length }} 个病害
        </el-tag>
      </div>
      <div class="controls-right">
        <el-input
          v-model="searchText" placeholder="搜索区域/地址/类型"
          size="small" clearable style="width:180px"
        >
          <template #prefix><el-icon><Search /></el-icon></template>
        </el-input>
        <el-select v-model="statusFilter" placeholder="全部状态" clearable size="small" style="width:110px" @change="renderMarkers">
          <el-option v-for="(label, val) in STATUS_CN" :key="val" :label="label" :value="val" />
        </el-select>
        <el-button size="small" :type="mapLayer === 'heatmap' ? 'warning' : 'primary'" @click="toggleLayer">
          <el-icon><component :is="mapLayer === 'heatmap' ? 'MapLocation' : 'DataLine'" /></el-icon>
          {{ mapLayer === 'heatmap' ? '标记模式' : '热力图' }}
        </el-button>
        <el-button size="small" @click="loadDefects" :loading="loading">
          <el-icon><Refresh /></el-icon>
        </el-button>
      </div>
    </div>

    <!-- 主体：左侧列表 + 右侧地图 -->
    <div class="map-body">

      <!-- 左侧病害列表 -->
      <div class="defect-list">
        <div class="list-header">
          病害列表
          <span class="list-count">{{ filteredDefects.length }}</span>
        </div>
        <div class="list-scroll">
          <div
            v-for="d in filteredDefects" :key="d.id"
            class="list-item"
            :class="{ active: selectedDefect?.id === d.id }"
            @click="flyTo(d)"
          >
            <div class="item-dot" :style="{ background: SEV_COLOR[d.severity] }"></div>
            <div class="item-body">
              <div class="item-title">
                <span>{{ TYPE_CN[d.defect_type] || d.defect_type }}</span>
                <el-tag :type="SEV_TYPE[d.severity]" size="small">{{ SEV_CN[d.severity] }}</el-tag>
              </div>
              <div class="item-sub">
                <el-icon :size="11"><MapLocation /></el-icon>
                {{ d.district || '' }}{{ d.address ? ' · ' + d.address : '' }}
              </div>
              <div class="item-meta">
                <el-tag :type="STATUS_TYPE[d.status] as any" size="small">{{ STATUS_CN[d.status] }}</el-tag>
                <span>{{ d.created_at?.slice(0, 10) }}</span>
              </div>
            </div>
          </div>
          <el-empty v-if="filteredDefects.length === 0 && !loading" description="暂无数据" :image-size="60" />
        </div>
      </div>

      <!-- 右侧地图 -->
      <div class="map-wrap">
        <div ref="mapContainer" class="map-container" />

        <!-- 点击标记后的详情卡片 -->
        <transition name="slide-in">
          <div v-if="selectedDefect" class="defect-popup">
            <div class="popup-header">
              <div class="popup-title">
                <span class="popup-dot" :style="{ background: SEV_COLOR[selectedDefect.severity] }"></span>
                {{ TYPE_CN[selectedDefect.defect_type] || selectedDefect.defect_type }}
              </div>
              <el-button text size="small" @click="selectedDefect = null"><el-icon><Close /></el-icon></el-button>
            </div>
            <div class="popup-content">
              <div class="popup-badges">
                <el-tag :type="SEV_TYPE[selectedDefect.severity]" size="small">{{ SEV_CN[selectedDefect.severity] }}</el-tag>
                <el-tag :type="STATUS_TYPE[selectedDefect.status] as any" size="small">{{ STATUS_CN[selectedDefect.status] }}</el-tag>
              </div>
              <div class="popup-row"><span class="plabel">区域</span><span>{{ selectedDefect.district || '-' }}</span></div>
              <div class="popup-row"><span class="plabel">地址</span><span class="pval-sm">{{ selectedDefect.address || '暂无' }}</span></div>
              <div class="popup-row">
                <span class="plabel">置信度</span>
                <el-progress :percentage="Math.round((selectedDefect.confidence || 0) * 100)" :stroke-width="5" color="#006EFF" style="flex:1" />
              </div>
              <div class="popup-row"><span class="plabel">坐标</span><span class="pval-sm coord">{{ selectedDefect.latitude?.toFixed(5) }}, {{ selectedDefect.longitude?.toFixed(5) }}</span></div>
              <div class="popup-row"><span class="plabel">时间</span><span>{{ selectedDefect.created_at?.slice(0, 10) }}</span></div>
              <img v-if="selectedDefect.image_path" :src="selectedDefect.image_path" class="popup-img" />
            </div>
          </div>
        </transition>

        <!-- 图例 -->
        <div class="map-legend">
          <div class="legend-title">严重程度</div>
          <div v-for="(color, sev) in SEV_COLOR" :key="sev" class="legend-item">
            <span class="legend-dot" :style="{ background: color }"></span>
            <span>{{ SEV_CN[sev] }}</span>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<style scoped>
.map-page { color: #1a2c52; height: calc(100vh - 92px); display: flex; flex-direction: column; overflow: hidden; }

/* 顶部控制栏 */
.map-controls {
  display: flex; align-items: center; justify-content: space-between;
  margin-bottom: 12px; background: #fff; border: 1px solid #e8edf3;
  border-radius: 8px; padding: 10px 16px; flex-shrink: 0;
}
.controls-left { display: flex; align-items: center; gap: 8px; }
.controls-left h2 { font-size: 18px; font-weight: 700; margin: 0; color: #1a2c52; }
.controls-right { display: flex; align-items: center; gap: 8px; }

/* 主体 */
.map-body { flex: 1; display: flex; gap: 12px; overflow: hidden; }

/* 左侧列表 */
.defect-list {
  width: 280px; flex-shrink: 0;
  background: #fff; border: 1px solid #e8edf3; border-radius: 8px;
  display: flex; flex-direction: column; overflow: hidden;
}
.list-header {
  padding: 12px 16px; border-bottom: 1px solid #e8edf3;
  font-size: 13px; font-weight: 600; color: #1a2c52;
  display: flex; align-items: center; justify-content: space-between;
  background: #f8fafc; flex-shrink: 0;
}
.list-count {
  background: #006EFF; color: #fff; border-radius: 10px;
  padding: 1px 8px; font-size: 11px;
}
.list-scroll { flex: 1; overflow-y: auto; }
.list-item {
  display: flex; gap: 10px; padding: 10px 14px;
  border-bottom: 1px solid #f0f2f5; cursor: pointer;
  transition: background 0.15s;
}
.list-item:hover { background: #f5f8ff; }
.list-item.active { background: #e8f0ff; border-left: 3px solid #006EFF; }
.item-dot { width: 8px; height: 8px; border-radius: 50%; flex-shrink: 0; margin-top: 4px; }
.item-body { flex: 1; min-width: 0; }
.item-title { display: flex; align-items: center; justify-content: space-between; margin-bottom: 3px; font-size: 13px; font-weight: 500; color: #1a2c52; }
.item-sub { font-size: 11px; color: #8898aa; margin-bottom: 4px; display: flex; align-items: center; gap: 3px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.item-meta { display: flex; align-items: center; justify-content: space-between; font-size: 11px; color: #a0aec0; }

/* 右侧地图 */
.map-wrap { flex: 1; position: relative; border-radius: 8px; overflow: hidden; border: 1px solid #e8edf3; }
.map-container { width: 100%; height: 100%; }

/* 详情弹窗 */
.defect-popup {
  position: absolute; right: 14px; top: 14px; width: 292px;
  background: #fff; border: 1px solid #e8edf3; border-radius: 10px;
  box-shadow: 0 6px 24px rgba(0,0,0,0.13); z-index: 200; overflow: hidden;
}
.popup-header {
  display: flex; align-items: center; justify-content: space-between;
  padding: 11px 14px; border-bottom: 1px solid #e8edf3;
  background: #f8fafc;
}
.popup-title { display: flex; align-items: center; gap: 7px; font-weight: 600; font-size: 14px; color: #1a2c52; }
.popup-dot { width: 10px; height: 10px; border-radius: 50%; flex-shrink: 0; }
.popup-content { padding: 12px 14px; max-height: 380px; overflow-y: auto; }
.popup-badges { display: flex; gap: 6px; margin-bottom: 10px; }
.popup-row { display: flex; align-items: baseline; gap: 8px; margin-bottom: 8px; font-size: 13px; }
.plabel { color: #8898aa; min-width: 44px; flex-shrink: 0; font-size: 12px; }
.pval-sm { font-size: 12px; color: #4a5568; }
.coord { font-family: monospace; font-size: 11px; color: #6b7a99; }
.popup-img { width: 100%; border-radius: 6px; margin-top: 8px; border: 1px solid #e8edf3; display: block; }

/* 图例 */
.map-legend {
  position: absolute; left: 14px; bottom: 28px;
  background: #fff; border: 1px solid #e8edf3;
  border-radius: 8px; padding: 10px 14px; z-index: 100;
  box-shadow: 0 2px 8px rgba(0,0,0,0.08);
}
.legend-title { font-size: 11px; color: #8898aa; margin-bottom: 6px; font-weight: 600; letter-spacing: 0.5px; }
.legend-item { display: flex; align-items: center; gap: 6px; font-size: 12px; color: #4a5568; margin-bottom: 4px; }
.legend-dot { width: 10px; height: 10px; border-radius: 50%; flex-shrink: 0; }

/* 动画 */
.slide-in-enter-active { transition: all 0.2s ease; }
.slide-in-leave-active { transition: all 0.15s ease; }
.slide-in-enter-from { opacity: 0; transform: translateX(20px); }
.slide-in-leave-to { opacity: 0; transform: translateX(20px); }

.spin { animation: spin 1s linear infinite; display: inline-block; }
@keyframes spin { to { transform: rotate(360deg); } }
</style>

<style>
@keyframes map-pulse {
  0%   { transform: scale(1);   opacity: 1; }
  60%  { transform: scale(2.2); opacity: 0.4; }
  100% { transform: scale(2.8); opacity: 0; }
}
</style>
