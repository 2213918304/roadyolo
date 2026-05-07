<script setup lang="ts">
import { ref, onUnmounted, reactive } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage, ElNotification, ElMessageBox } from 'element-plus'
import { detectApi, defectApi, taskApi, userApi } from '@/api'

const router = useRouter()
const activeTab = ref('image')
const conf = ref(0.25)
const loading = ref(false)
const result = ref<any>(null)
const imagePreview = ref('')
const imageFile = ref<File | null>(null)
const videoPreview = ref('')
const wsConnected = ref(false)
const cameraActive = ref(false)

// 保存病害对话框
const saveDialogVisible = ref(false)
const savingTarget = ref<any>(null)
const savedDefectId = ref<number | null>(null)
const workers = ref<any[]>([])
const saveForm = reactive({
  latitude: '',
  longitude: '',
  district: '',
  address: '',
  description: '',
})
const assignForm = reactive({ assignee_id: null as number | null, title: '', description: '' })
const saveStep = ref<'form' | 'assign' | 'done'>('form')
const geoStatus = ref<'idle' | 'loading' | 'ok' | 'error'>('idle')

let ws: WebSocket | null = null
let cameraStream: MediaStream | null = null
let cameraTimer: number | null = null
let videoTimer: number | null = null
const videoRef = ref<HTMLVideoElement | null>(null)   // 视频文件
const canvasRef = ref<HTMLCanvasElement | null>(null) // 视频文件用
const cameraRef = ref<HTMLVideoElement | null>(null)  // 摄像头
const cameraCanvasRef = ref<HTMLCanvasElement | null>(null) // 摄像头用

const TYPE_CN: Record<string, string> = {
  'Transverse Patch': '横向修补', 'Longitudinal Patch': '纵向修补',
  'Transverse Crack': '横向裂缝', 'Longitudinal Crack': '纵向裂缝',
  'Manhole Cover': '井盖', 'Pothole': '坑洞', 'Alligator Crack': '龟裂',
}
const SEV_COLOR: Record<string, string> = { critical: '#f5222d', high: '#fa8c16', medium: '#1677ff', low: '#52c41a' }
const SEV_CN: Record<string, string> = { critical: '紧急', high: '高', medium: '中', low: '低' }
const SEV_TYPE: Record<string, string> = { critical: 'danger', high: 'warning', medium: 'primary', low: 'success' }

async function handleImageUpload(file: File) {
  imageFile.value = file
  imagePreview.value = URL.createObjectURL(file)
  result.value = null
  loading.value = true
  try {
    result.value = await detectApi.image(file, conf.value)
    if ((result.value as any).count === 0) ElMessage.info('未检测到病害目标')
  } catch (e: any) {
    ElMessage.error('检测失败：' + e)
  } finally {
    loading.value = false
  }
  return false
}

function openSaveDialog(det: any) {
  savingTarget.value = det
  savedDefectId.value = null
  saveStep.value = 'form'
  geoStatus.value = 'idle'
  Object.assign(saveForm, { latitude: '', longitude: '', district: '', address: '', description: '' })
  Object.assign(assignForm, { assignee_id: null, title: `修复${TYPE_CN[det.class_name] || det.class_name}`, description: '' })
  saveDialogVisible.value = true
  getGeoLocation()
  userApi.workers().then((w: any) => { workers.value = w })
}

function getGeoLocation() {
  if (!navigator.geolocation) {
    geoStatus.value = 'error'
    ElMessage.warning('浏览器不支持定位')
    return
  }
  geoStatus.value = 'loading'
  navigator.geolocation.getCurrentPosition(
    (pos) => {
      saveForm.latitude = pos.coords.latitude.toFixed(6)
      saveForm.longitude = pos.coords.longitude.toFixed(6)
      geoStatus.value = 'ok'
    },
    (err) => {
      geoStatus.value = 'error'
      ElMessage.warning('定位失败：' + (err.code === 1 ? '请允许浏览器访问位置' : err.message))
    },
    { timeout: 8000, enableHighAccuracy: true }
  )
}

async function confirmSaveDefect() {
  const det = savingTarget.value
  try {
    const res: any = await defectApi.create({
      defect_type: det.class_name.toLowerCase().replace(/ /g, '_'),
      confidence: det.confidence,
      severity: det.severity,
      source: 'ai_detection',
      latitude: saveForm.latitude ? Number(saveForm.latitude) : null,
      longitude: saveForm.longitude ? Number(saveForm.longitude) : null,
      district: saveForm.district,
      address: saveForm.address,
      description: saveForm.description,
      image_path: result.value?.orig_url || null,
      annotated_image_path: result.value?.ann_url || null,
    })
    savedDefectId.value = res.id
    saveStep.value = 'assign'
    ElMessage.success('病害已保存，可选择立即派单')
  } catch (e: any) {
    ElMessage.error('保存失败：' + e)
  }
}

async function confirmAssign() {
  if (!assignForm.assignee_id) {
    finishSave()
    return
  }
  try {
    await taskApi.create({
      title: assignForm.title,
      description: assignForm.description,
      task_type: 'repair',
      defect_id: savedDefectId.value,
      assignee_id: assignForm.assignee_id,
      district: saveForm.district,
    })
    saveStep.value = 'done'
  } catch (e: any) {
    ElMessage.error('派单失败：' + e)
  }
}

function finishSave() {
  saveDialogVisible.value = false
  ElNotification({ title: '操作完成', message: '病害已记录，可在地图和病害管理中查看', type: 'success', duration: 4000 })
}

function goToMap() {
  saveDialogVisible.value = false
  router.push('/map')
}

function goToDefects() {
  saveDialogVisible.value = false
  router.push('/defects')
}

function startVideoWs() {
  const proto = location.protocol === 'https:' ? 'wss' : 'ws'
  ws = new WebSocket(`${proto}://${location.host}/api/detect/video/ws`)
  ws.onopen = () => {
    wsConnected.value = true
    // 视频文件模式：自动播放并定时推帧
    if (videoPreview.value && videoRef.value) {
      videoRef.value.play()
      videoTimer = setInterval(processVideoFrame, 300) as unknown as number
    }
  }
  ws.onclose = () => { wsConnected.value = false }
  ws.onerror = () => { ElMessage.error('WebSocket 连接失败，请确认后端已启动') }
  ws.onmessage = (e) => { result.value = JSON.parse(e.data) }
}

function stopVideoWs() {
  if (videoTimer) { clearInterval(videoTimer); videoTimer = null }
  if (videoRef.value && videoPreview.value) videoRef.value.pause()
  ws?.close(); ws = null; wsConnected.value = false
  // 不清空 result，保留最后一帧结果
}

function handleVideoUpload(file: File) {
  videoPreview.value = URL.createObjectURL(file); return false
}

function processVideoFrame() {
  const vid = videoRef.value
  const cvs = canvasRef.value
  if (!vid || !cvs || !ws || ws.readyState !== 1) return
  // 视频已结束或未就绪则停止
  if (vid.ended || vid.paused || vid.videoWidth === 0) return
  const ctx = cvs.getContext('2d')!
  cvs.width = vid.videoWidth
  cvs.height = vid.videoHeight
  ctx.drawImage(vid, 0, 0)
  ws.send(JSON.stringify({ frame: cvs.toDataURL('image/jpeg', 0.7).split(',')[1], conf: conf.value }))
}

function processCameraFrame() {
  const vid = cameraRef.value
  const cvs = cameraCanvasRef.value
  if (!vid || !cvs || !ws || ws.readyState !== 1) return
  const ctx = cvs.getContext('2d')!
  cvs.width = vid.videoWidth
  cvs.height = vid.videoHeight
  ctx.drawImage(vid, 0, 0)
  ws.send(JSON.stringify({ frame: cvs.toDataURL('image/jpeg', 0.7).split(',')[1], conf: conf.value }))
}

async function startCamera() {
  try {
    cameraStream = await navigator.mediaDevices.getUserMedia({ video: true })
    if (cameraRef.value) cameraRef.value.srcObject = cameraStream
    cameraActive.value = true
    startVideoWs()
    cameraTimer = setInterval(processCameraFrame, 200) as unknown as number
  } catch { ElMessage.error('无法访问摄像头') }
}

function stopCamera() {
  if (cameraTimer) { clearInterval(cameraTimer); cameraTimer = null }
  cameraStream?.getTracks().forEach(t => t.stop())
  cameraStream = null; cameraActive.value = false; stopVideoWs()
}

onUnmounted(() => { stopCamera(); stopVideoWs(); if (videoTimer) clearInterval(videoTimer) })
</script>

<template>
  <div class="detect-page">
    <!-- 页头 -->
    <div class="page-header">
      <div>
        <h2>智能检测</h2>
        <p class="page-desc">上传图片、视频或开启摄像头，AI 自动识别路面病害并关联地图</p>
      </div>
      <div class="conf-bar">
        <span class="conf-label">置信度阈值</span>
        <el-slider v-model="conf" :min="0.1" :max="0.9" :step="0.05" style="width:160px" show-input-controls size="small" />
        <el-tag type="info" size="small">{{ conf }}</el-tag>
      </div>
    </div>

    <!-- 流程说明 -->
    <div class="workflow-banner">
      <div class="wf-step done"><el-icon><Upload /></el-icon><span>上传/采集图像</span></div>
      <el-icon class="wf-arrow"><ArrowRight /></el-icon>
      <div class="wf-step done"><el-icon><Cpu /></el-icon><span>AI 自动检测</span></div>
      <el-icon class="wf-arrow"><ArrowRight /></el-icon>
      <div class="wf-step"><el-icon><MapLocation /></el-icon><span>填写位置信息</span></div>
      <el-icon class="wf-arrow"><ArrowRight /></el-icon>
      <div class="wf-step"><el-icon><DocumentAdd /></el-icon><span>保存病害记录</span></div>
      <el-icon class="wf-arrow"><ArrowRight /></el-icon>
      <div class="wf-step"><el-icon><Avatar /></el-icon><span>派单维修工</span></div>
      <el-icon class="wf-arrow"><ArrowRight /></el-icon>
      <div class="wf-step"><el-icon><Location /></el-icon><span>地图实时显示</span></div>
    </div>

    <el-tabs v-model="activeTab" class="detect-tabs">
      <!-- 图片检测 -->
      <el-tab-pane name="image">
        <template #label>
          <span class="tab-label"><el-icon><Picture /></el-icon> 图片检测</span>
        </template>
        <div class="detect-layout">
          <div class="panel upload-panel">
            <div class="panel-title">
              <el-icon><Upload /></el-icon> 上传路面图片
            </div>
            <el-upload
              drag :before-upload="handleImageUpload" accept="image/*"
              :show-file-list="false" class="uploader"
            >
              <div v-if="!imagePreview" class="upload-hint">
                <el-icon :size="40" color="#bcc8d4"><PictureFilled /></el-icon>
                <p class="hint-main">点击或拖拽上传路面图片</p>
                <p class="hint-sub">支持 JPG、PNG、BMP，最大 20MB</p>
              </div>
              <img v-else :src="imagePreview" class="preview-img" />
            </el-upload>
            <div v-if="loading" class="loading-overlay">
              <el-icon class="spin" :size="36" color="#006EFF"><Loading /></el-icon>
              <p>YOLOv8x 检测中...</p>
            </div>
          </div>

          <div class="panel result-panel">
            <div class="panel-title">
              <el-icon><DataAnalysis /></el-icon> 检测结果
              <el-tag v-if="result" type="primary" size="small" style="margin-left:8px">{{ result.count }} 个目标</el-tag>
              <el-tag v-if="result" size="small" style="margin-left:4px">{{ result.inference_ms ?? '-' }}ms</el-tag>
            </div>
            <template v-if="result">
              <img
                v-if="result.annotated_image"
                :src="`data:image/jpeg;base64,${result.annotated_image}`"
                class="ann-img"
              />
              <div v-if="result.detections?.length" class="det-list">
                <div v-for="(det, i) in result.detections" :key="i" class="det-card">
                  <div class="det-card-left">
                    <el-icon :size="20" color="#006EFF"><WarnTriangleFilled /></el-icon>
                    <div>
                      <div class="det-type">{{ TYPE_CN[det.class_name] || det.class_name }}</div>
                      <div class="det-meta">置信度 {{ Math.round(det.confidence * 100) }}%</div>
                    </div>
                  </div>
                  <div class="det-card-right">
                    <el-tag :type="SEV_TYPE[det.severity]" size="small">{{ SEV_CN[det.severity] }}</el-tag>
                    <el-button
                      type="primary" size="small" @click="openSaveDialog(det)"
                      style="margin-left:8px"
                    >
                      <el-icon><DocumentAdd /></el-icon> 记录病害
                    </el-button>
                  </div>
                </div>
              </div>
              <el-empty v-else description="未检测到病害目标" :image-size="80" />
            </template>
            <div v-else class="result-placeholder">
              <el-icon :size="48" color="#d1dbe8"><PictureFilled /></el-icon>
              <p>上传图片后将在此显示检测结果</p>
            </div>
          </div>
        </div>
      </el-tab-pane>

      <!-- 视频检测 -->
      <el-tab-pane name="video">
        <template #label>
          <span class="tab-label"><el-icon><VideoPlay /></el-icon> 视频检测</span>
        </template>
        <div class="detect-layout">
          <div class="panel upload-panel">
            <div class="panel-title">
              <el-icon><VideoPlay /></el-icon> 上传视频文件
              <el-tag v-if="wsConnected" type="success" size="small" style="margin-left:auto">
                <span class="rec-dot" style="display:inline-block;width:6px;height:6px;border-radius:50%;background:#52c41a;margin-right:4px"></span>检测中
              </el-tag>
            </div>
            <!-- 未上传时显示拖拽区 -->
            <el-upload
              v-if="!videoPreview"
              drag :before-upload="handleVideoUpload" accept="video/*" :show-file-list="false" class="uploader"
            >
              <div class="upload-hint">
                <el-icon :size="40" color="#bcc8d4"><Film /></el-icon>
                <p class="hint-main">点击或拖拽上传视频</p>
                <p class="hint-sub">支持 MP4、AVI、MOV</p>
              </div>
            </el-upload>
            <!-- 已上传：视频铺满面板 -->
            <div v-if="videoPreview" class="video-wrap">
              <video
                ref="videoRef" :src="videoPreview" controls class="video-player"
                @ended="stopVideoWs"
              />
            </div>
            <canvas ref="canvasRef" style="display:none" />
            <div v-if="videoPreview" style="display:flex;gap:8px;margin-top:10px">
              <el-button
                :type="wsConnected ? 'danger' : 'primary'"
                @click="wsConnected ? stopVideoWs() : startVideoWs()"
                style="flex:1"
              >
                <el-icon><component :is="wsConnected ? 'VideoPause' : 'VideoPlay'" /></el-icon>
                {{ wsConnected ? '停止检测' : '开始逐帧检测' }}
              </el-button>
              <el-button @click="videoPreview=''; result=null; stopVideoWs()">
                <el-icon><Delete /></el-icon>
              </el-button>
            </div>
          </div>
          <div class="panel result-panel">
            <div class="panel-title">
              <el-icon><DataAnalysis /></el-icon> 实时结果
              <el-badge v-if="wsConnected" is-dot type="success" style="margin-left:8px">
                <el-tag type="success" size="small">检测中</el-tag>
              </el-badge>
            </div>
            <template v-if="result">
              <!-- 标注图优先展示 -->
              <img
                v-if="result.annotated_image"
                :src="`data:image/jpeg;base64,${result.annotated_image}`"
                class="ann-img"
                style="margin-bottom:10px"
              />
              <div v-if="result.detections?.length" class="det-list">
                <div v-for="(det, i) in result.detections" :key="i" class="det-card">
                  <div class="det-card-left">
                    <el-icon :size="20" color="#006EFF"><WarnTriangleFilled /></el-icon>
                    <div>
                      <div class="det-type">{{ TYPE_CN[det.class_name] || det.class_name }}</div>
                      <div class="det-meta">置信度 {{ Math.round(det.confidence * 100) }}%</div>
                    </div>
                  </div>
                  <el-tag :type="SEV_TYPE[det.severity]" size="small">{{ SEV_CN[det.severity] }}</el-tag>
                </div>
              </div>
              <el-empty v-else description="未检测到病害" :image-size="60" />
            </template>
            <div v-else class="result-placeholder">
              <el-icon :size="48" color="#d1dbe8"><Film /></el-icon>
              <p>播放视频后开始实时检测</p>
            </div>
          </div>
        </div>
      </el-tab-pane>

      <!-- 摄像头 -->
      <el-tab-pane name="camera">
        <template #label>
          <span class="tab-label"><el-icon><Camera /></el-icon> 摄像头检测</span>
        </template>
        <div class="detect-layout">
          <div class="panel upload-panel">
            <div class="panel-title"><el-icon><Camera /></el-icon> 实时摄像头</div>
            <div class="camera-box">
              <video ref="cameraRef" autoplay muted class="camera-video" />
              <canvas ref="cameraCanvasRef" style="display:none" />
              <div v-if="!cameraActive" class="camera-mask">
                <el-icon :size="48" color="#bcc8d4"><Camera /></el-icon>
                <p>摄像头未开启</p>
              </div>
              <div v-if="cameraActive" class="camera-badge">
                <span class="rec-dot"></span> 实时检测
              </div>
            </div>
            <el-button
              :type="cameraActive ? 'danger' : 'primary'"
              @click="cameraActive ? stopCamera() : startCamera()"
              style="width:100%;margin-top:10px"
            >
              <el-icon><component :is="cameraActive ? 'SwitchButton' : 'Camera'" /></el-icon>
              {{ cameraActive ? '停止摄像头' : '开启摄像头检测' }}
            </el-button>
          </div>
          <div class="panel result-panel">
            <div class="panel-title"><el-icon><DataAnalysis /></el-icon> 实时结果</div>
            <img v-if="result?.annotated_image && cameraActive" :src="`data:image/jpeg;base64,${result.annotated_image}`" class="ann-img" />
            <div v-if="result?.detections?.length" class="det-list" style="margin-top:8px">
              <div v-for="(det, i) in result.detections" :key="i" class="det-card">
                <div class="det-card-left">
                  <el-icon :size="20" color="#006EFF"><WarnTriangleFilled /></el-icon>
                  <div>
                    <div class="det-type">{{ TYPE_CN[det.class_name] || det.class_name }}</div>
                    <div class="det-meta">置信度 {{ Math.round(det.confidence * 100) }}%</div>
                  </div>
                </div>
                <div class="det-card-right">
                  <el-tag :type="SEV_TYPE[det.severity]" size="small">{{ SEV_CN[det.severity] }}</el-tag>
                  <el-button type="primary" size="small" @click="openSaveDialog(det)" style="margin-left:8px">
                    <el-icon><DocumentAdd /></el-icon> 记录
                  </el-button>
                </div>
              </div>
            </div>
            <div v-else class="result-placeholder">
              <el-icon :size="48" color="#d1dbe8"><Camera /></el-icon>
              <p>开启摄像头后实时显示检测结果</p>
            </div>
          </div>
        </div>
      </el-tab-pane>
    </el-tabs>

    <!-- 保存病害 & 派单对话框 -->
    <el-dialog v-model="saveDialogVisible" width="520px" :show-close="false" class="save-dialog">
      <template #header>
        <div class="dialog-header">
          <div class="dialog-title-row">
            <el-icon color="#006EFF" :size="20"><DocumentAdd /></el-icon>
            <span>记录病害 · 派单维修</span>
          </div>
          <el-steps :active="saveStep === 'form' ? 0 : saveStep === 'assign' ? 1 : 2" size="small" style="width:260px">
            <el-step title="位置信息" />
            <el-step title="派单" />
            <el-step title="完成" />
          </el-steps>
        </div>
      </template>

      <!-- Step 1: 填写位置 -->
      <div v-if="saveStep === 'form'">
        <div class="det-summary" v-if="savingTarget">
          <el-descriptions :column="2" size="small" border>
            <el-descriptions-item label="病害类型">
              <el-tag type="primary" size="small">{{ TYPE_CN[savingTarget.class_name] }}</el-tag>
            </el-descriptions-item>
            <el-descriptions-item label="严重程度">
              <el-tag :type="SEV_TYPE[savingTarget.severity]" size="small">{{ SEV_CN[savingTarget.severity] }}</el-tag>
            </el-descriptions-item>
            <el-descriptions-item label="置信度">{{ Math.round(savingTarget.confidence * 100) }}%</el-descriptions-item>
            <el-descriptions-item label="来源">AI 自动检测</el-descriptions-item>
          </el-descriptions>
        </div>
        <el-form :model="saveForm" label-width="80px" size="small" style="margin-top:16px">
          <el-form-item label="区域">
            <el-input v-model="saveForm.district" placeholder="如：中山区" />
          </el-form-item>
          <el-form-item label="详细地址">
            <el-input v-model="saveForm.address" placeholder="道路名称或地标" />
          </el-form-item>
          <el-form-item label="GPS坐标">
            <div style="display:flex;gap:8px;align-items:center;width:100%">
              <el-input v-model="saveForm.latitude" placeholder="纬度" style="flex:1">
                <template #prefix><el-icon><Location /></el-icon></template>
              </el-input>
              <el-input v-model="saveForm.longitude" placeholder="经度" style="flex:1" />
              <el-button
                size="small"
                :type="geoStatus === 'ok' ? 'success' : geoStatus === 'error' ? 'danger' : 'primary'"
                :loading="geoStatus === 'loading'"
                @click="getGeoLocation"
                style="white-space:nowrap"
              >
                <el-icon v-if="geoStatus !== 'loading'"><Aim /></el-icon>
                {{ geoStatus === 'loading' ? '定位中' : geoStatus === 'ok' ? '已定位' : geoStatus === 'error' ? '重试' : '自动定位' }}
              </el-button>
            </div>
            <div v-if="geoStatus === 'ok'" class="geo-ok-tip">
              <el-icon color="#52c41a"><CircleCheckFilled /></el-icon>
              坐标已自动填入，可手动修正
            </div>
            <div v-if="geoStatus === 'error'" class="geo-err-tip">
              <el-icon color="#f5222d"><WarnTriangleFilled /></el-icon>
              自动定位失败，请手动输入坐标或稍后重试
            </div>
          </el-form-item>
          <el-form-item label="备注">
            <el-input v-model="saveForm.description" type="textarea" :rows="2" placeholder="补充说明" />
          </el-form-item>
        </el-form>
      </div>

      <!-- Step 2: 派单 -->
      <div v-if="saveStep === 'assign'">
        <el-alert title="病害已成功保存，已同步至地图" type="success" show-icon :closable="false" style="margin-bottom:16px" />
        <el-form :model="assignForm" label-width="80px" size="small">
          <el-form-item label="工单标题">
            <el-input v-model="assignForm.title" />
          </el-form-item>
          <el-form-item label="指派给">
            <el-select v-model="assignForm.assignee_id" placeholder="选择维修工（可跳过）" clearable style="width:100%">
              <el-option v-for="w in workers" :key="w.id" :label="w.full_name || w.username" :value="w.id" />
            </el-select>
          </el-form-item>
          <el-form-item label="备注">
            <el-input v-model="assignForm.description" type="textarea" :rows="2" placeholder="维修说明" />
          </el-form-item>
        </el-form>
      </div>

      <!-- Step 3: 完成 -->
      <div v-if="saveStep === 'done'" class="done-state">
        <el-icon :size="56" color="#52c41a"><CircleCheckFilled /></el-icon>
        <h3>操作完成</h3>
        <p>病害已记录，工单已派发</p>
        <div class="done-actions">
          <el-button type="primary" @click="goToMap">
            <el-icon><MapLocation /></el-icon> 查看地图
          </el-button>
          <el-button @click="goToDefects">
            <el-icon><List /></el-icon> 病害列表
          </el-button>
          <el-button @click="finishSave">继续检测</el-button>
        </div>
      </div>

      <template #footer v-if="saveStep !== 'done'">
        <el-button @click="saveDialogVisible = false">取消</el-button>
        <el-button v-if="saveStep === 'form'" type="primary" @click="confirmSaveDefect">
          <el-icon><Check /></el-icon> 保存病害
        </el-button>
        <el-button v-if="saveStep === 'assign'" @click="finishSave">跳过派单</el-button>
        <el-button v-if="saveStep === 'assign'" type="primary" @click="confirmAssign">
          <el-icon><Promotion /></el-icon> 立即派单
        </el-button>
      </template>
    </el-dialog>
  </div>
</template>

<style scoped>
.detect-page { color: #1a2c52; }
.page-header { display:flex; align-items:flex-start; justify-content:space-between; margin-bottom:16px; }
.page-header h2 { font-size:20px; font-weight:700; color:#1a2c52; margin:0 0 4px; }
.page-desc { font-size:13px; color:#8898aa; margin:0; }
.conf-bar { display:flex; align-items:center; gap:10px; background:#fff; border:1px solid #e8edf3; border-radius:8px; padding:10px 16px; }
.conf-label { font-size:13px; color:#4a5568; white-space:nowrap; }

.workflow-banner {
  display:flex; align-items:center; background:#fff;
  border:1px solid #e8edf3; border-radius:8px; padding:12px 20px;
  margin-bottom:16px; gap:6px;
}
.wf-step { display:flex; align-items:center; gap:5px; font-size:12px; color:#8898aa; white-space:nowrap; }
.wf-step.done { color:#006EFF; }
.wf-arrow { color:#c8d0dc; font-size:14px; }

.detect-tabs :deep(.el-tabs__header) { border-bottom:1px solid #e8edf3; margin-bottom:0; }
.detect-tabs :deep(.el-tabs__item) { font-size:13px; color:#6b7a99; height:44px; }
.detect-tabs :deep(.el-tabs__item.is-active) { color:#006EFF; font-weight:600; }
.detect-tabs :deep(.el-tabs__active-bar) { background:#006EFF; }
.tab-label { display:flex; align-items:center; gap:5px; }

.detect-layout { display:grid; grid-template-columns:1fr 1fr; gap:16px; margin-top:16px; }
.panel { background:#fff; border:1px solid #e8edf3; border-radius:8px; padding:16px; position:relative; }
.panel-title { display:flex; align-items:center; gap:6px; font-size:13px; font-weight:600; color:#1a2c52; margin-bottom:12px; }

.uploader :deep(.el-upload-dragger) {
  background:#fafbfc; border:1.5px dashed #c8d6e5; border-radius:8px;
  height:260px; display:flex; align-items:center; justify-content:center; transition:border-color 0.2s;
}
.uploader :deep(.el-upload-dragger:hover) { border-color:#006EFF; background:#f0f6ff; }
.upload-hint { text-align:center; }
.hint-main { font-size:14px; color:#4a5568; margin:10px 0 4px; }
.hint-sub { font-size:12px; color:#a0aec0; margin:0; }
.preview-img { max-height:256px; max-width:100%; border-radius:6px; object-fit:contain; }

.loading-overlay {
  position:absolute; inset:0; background:rgba(255,255,255,0.88);
  border-radius:8px; display:flex; flex-direction:column;
  align-items:center; justify-content:center; gap:10px;
  color:#006EFF; font-size:13px;
}
.spin { animation:spin 1s linear infinite; }
@keyframes spin { to { transform:rotate(360deg); } }

.ann-img { width:100%; border-radius:6px; margin-bottom:12px; }
.det-list { display:flex; flex-direction:column; gap:8px; }
.det-card {
  display:flex; align-items:center; justify-content:space-between;
  padding:10px 12px; border:1px solid #e8edf3; border-radius:6px;
  background:#fafbfc; transition:border-color 0.2s;
}
.det-card:hover { border-color:#006EFF; background:#f0f6ff; }
.det-card-left { display:flex; align-items:center; gap:10px; }
.det-card-right { display:flex; align-items:center; }
.det-type { font-size:13px; font-weight:600; color:#1a2c52; }
.det-meta { font-size:12px; color:#8898aa; margin-top:2px; }

.result-placeholder { height:200px; display:flex; flex-direction:column; align-items:center; justify-content:center; gap:10px; color:#a0aec0; font-size:13px; }

.video-wrap { width:100%; border-radius:8px; overflow:hidden; background:#000; }
.video-player { width:100%; display:block; border-radius:8px; max-height:320px; object-fit:contain; background:#000; }
.camera-box { position:relative; background:#f0f2f5; border-radius:8px; overflow:hidden; height:260px; }
.camera-video { width:100%; height:100%; object-fit:cover; }
.camera-mask { position:absolute; inset:0; display:flex; flex-direction:column; align-items:center; justify-content:center; gap:8px; color:#a0aec0; font-size:13px; }
.camera-badge { position:absolute; top:10px; left:10px; background:rgba(245,34,45,0.9); color:#fff; font-size:12px; padding:3px 10px; border-radius:12px; display:flex; align-items:center; gap:5px; }
.rec-dot { width:7px; height:7px; border-radius:50%; background:#fff; animation:pulse 1.2s infinite; }
@keyframes pulse { 0%,100%{opacity:1} 50%{opacity:0.3} }

/* 对话框 */
.dialog-header { display:flex; align-items:center; justify-content:space-between; }
.dialog-title-row { display:flex; align-items:center; gap:8px; font-size:16px; font-weight:600; color:#1a2c52; }
.det-summary { margin-bottom:4px; }
.done-state { text-align:center; padding:20px 0; }
.done-state h3 { color:#52c41a; font-size:20px; margin:12px 0 6px; }
.done-state p { color:#8898aa; font-size:13px; margin:0 0 20px; }
.done-actions { display:flex; gap:10px; justify-content:center; }
.save-dialog :deep(.el-dialog) { border-radius:10px; }
.save-dialog :deep(.el-dialog__header) { border-bottom:1px solid #e8edf3; padding:16px 20px; }
.save-dialog :deep(.el-dialog__body) { padding:16px 20px; }
.save-dialog :deep(.el-dialog__footer) { border-top:1px solid #e8edf3; padding:12px 20px; }
.geo-ok-tip { display:flex; align-items:center; gap:5px; font-size:12px; color:#52c41a; margin-top:4px; }
.geo-err-tip { display:flex; align-items:center; gap:5px; font-size:12px; color:#f5222d; margin-top:4px; }
</style>
