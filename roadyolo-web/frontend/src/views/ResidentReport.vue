<script setup lang="ts">
import { ref } from 'vue'
import { ElMessage } from 'element-plus'
import { detectApi, defectApi } from '@/api'

const step = ref(1)
const loading = ref(false)
const imageFile = ref<File | null>(null)
const imagePreview = ref('')
const detectResult = ref<any>(null)
const geoStatus = ref<'idle' | 'loading' | 'ok' | 'error'>('idle')
const form = ref({ description: '', latitude: '', longitude: '', district: '', phone: '' })

const TYPE_CN: Record<string, string> = {
  'Transverse Patch': '横向修补', 'Longitudinal Patch': '纵向修补',
  'Transverse Crack': '横向裂缝', 'Longitudinal Crack': '纵向裂缝',
  'Manhole Cover': '井盖', 'Pothole': '坑洞', 'Alligator Crack': '龟裂',
}
const SEV_TYPE: Record<string, string> = { critical: 'danger', high: 'warning', medium: 'primary', low: 'success' }
const SEV_CN: Record<string, string> = { critical: '紧急', high: '高危', medium: '中等', low: '轻微' }

function handleFileChange(e: Event) {
  const f = (e.target as HTMLInputElement).files?.[0]
  if (!f) return
  imageFile.value = f
  imagePreview.value = URL.createObjectURL(f)
}

async function detectImage() {
  if (!imageFile.value) { ElMessage.warning('请先选择图片'); return }
  loading.value = true
  try {
    detectResult.value = await detectApi.imageGuest(imageFile.value, 0.25)
    step.value = 2
    autoLocate()
  } catch (e: any) {
    ElMessage.error('检测失败：' + e)
  } finally { loading.value = false }
}

function autoLocate() {
  if (!navigator.geolocation) { geoStatus.value = 'error'; return }
  geoStatus.value = 'loading'
  navigator.geolocation.getCurrentPosition(
    (pos) => {
      form.value.latitude = pos.coords.latitude.toFixed(6)
      form.value.longitude = pos.coords.longitude.toFixed(6)
      geoStatus.value = 'ok'
    },
    (err) => {
      geoStatus.value = 'error'
      ElMessage.warning('自动定位失败，请手动输入坐标（' + (err.code === 1 ? '需授权位置权限' : err.message) + '）')
    },
    { timeout: 8000, enableHighAccuracy: true }
  )
}

async function submitReport() {
  if (!detectResult.value?.detections?.length) {
    ElMessage.warning('未检测到病害，无法提交')
    return
  }
  const det = detectResult.value.detections[0]
  loading.value = true
  try {
    await defectApi.create({
      defect_type: det.class_name.toLowerCase().replace(/ /g, '_'),
      confidence: det.confidence,
      severity: det.severity,
      source: 'resident_report',
      latitude: form.value.latitude ? Number(form.value.latitude) : null,
      longitude: form.value.longitude ? Number(form.value.longitude) : null,
      district: form.value.district,
      description: form.value.description,
      image_path: detectResult.value.orig_url || null,
      annotated_image_path: detectResult.value.ann_url || null,
    })
    step.value = 3
  } catch (e: any) {
    ElMessage.error('提交失败：' + e)
  } finally { loading.value = false }
}

function reset() {
  step.value = 1
  imageFile.value = null
  imagePreview.value = ''
  detectResult.value = null
  geoStatus.value = 'idle'
  form.value = { description: '', latitude: '', longitude: '', district: '', phone: '' }
}
</script>

<template>
  <div class="report-page">
    <div class="report-card">

      <!-- 顶部品牌栏 -->
      <div class="report-header">
        <div class="header-logo">
          <svg width="32" height="32" viewBox="0 0 32 32" fill="none">
            <rect width="32" height="32" rx="8" fill="#006EFF"/>
            <path d="M8 22 L16 10 L24 22" stroke="white" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round" fill="none"/>
            <circle cx="16" cy="10" r="2" fill="white"/>
          </svg>
          <div>
            <div class="header-title">路面病害上报</div>
            <div class="header-sub">发现路面问题，拍照即可上报</div>
          </div>
        </div>
      </div>

      <!-- 步骤条 -->
      <el-steps :active="step - 1" finish-status="success" style="margin:20px 0" size="small">
        <el-step title="拍照检测" />
        <el-step title="补充信息" />
        <el-step title="提交完成" />
      </el-steps>

      <!-- Step 1: 拍照 -->
      <div v-if="step === 1">
        <div class="upload-zone" @click="($refs.fileInput as HTMLInputElement).click()">
          <img v-if="imagePreview" :src="imagePreview" class="preview-img" />
          <div v-else class="upload-hint">
            <el-icon :size="48" color="#c8d6e5"><Camera /></el-icon>
            <p class="hint-main">点击拍照或从相册选择</p>
            <p class="hint-sub">支持 JPG / PNG，系统将自动识别病害</p>
          </div>
        </div>
        <input ref="fileInput" type="file" accept="image/*" capture="environment" style="display:none" @change="handleFileChange" />
        <el-button
          type="primary" size="large"
          :loading="loading" :disabled="!imageFile"
          @click="detectImage"
          style="width:100%;margin-top:14px;border-radius:8px"
        >
          <el-icon v-if="!loading"><Cpu /></el-icon>
          {{ loading ? 'AI 识别中...' : 'AI 智能识别' }}
        </el-button>
        <p v-if="imageFile && !loading" class="file-ready">
          <el-icon color="#52c41a"><CircleCheckFilled /></el-icon>
          已选择图片，点击上方按钮开始识别
        </p>
      </div>

      <!-- Step 2: 确认 & 填写位置 -->
      <div v-if="step === 2">
        <!-- 检测结果 -->
        <div v-if="detectResult?.detections?.length" class="det-result-box">
          <img :src="`data:image/jpeg;base64,${detectResult.annotated_image}`" class="ann-img" />
          <div class="det-summary">
            <div class="det-summary-title">
              <el-icon color="#006EFF"><WarnTriangleFilled /></el-icon>
              检测到 {{ detectResult.count }} 处病害
            </div>
            <div class="det-chips">
              <el-tag
                v-for="(d, i) in detectResult.detections" :key="i"
                :type="SEV_TYPE[d.severity]"
                size="small" style="margin:2px"
              >
                {{ TYPE_CN[d.class_name] || d.class_name }} · {{ Math.round(d.confidence * 100) }}%
                <span style="opacity:0.7"> · {{ SEV_CN[d.severity] }}</span>
              </el-tag>
            </div>
          </div>
        </div>
        <el-alert
          v-else title="未检测到病害，仍可填写位置信息手动上报"
          type="warning" show-icon :closable="false" style="margin-bottom:12px"
        />

        <!-- 位置信息 -->
        <div class="location-section">
          <div class="section-title">
            <el-icon color="#006EFF"><MapLocation /></el-icon>
            位置信息
            <span class="geo-badge" :class="geoStatus">
              <span v-if="geoStatus === 'loading'"><el-icon class="spin"><Loading /></el-icon> 定位中</span>
              <span v-else-if="geoStatus === 'ok'"><el-icon><CircleCheckFilled /></el-icon> 已自动定位</span>
              <span v-else-if="geoStatus === 'error'"><el-icon><WarnTriangleFilled /></el-icon> 定位失败</span>
            </span>
          </div>

          <el-form :model="form" size="small" label-width="70px">
            <el-form-item label="GPS坐标">
              <div style="display:flex;gap:6px;align-items:center;width:100%">
                <el-input v-model="form.latitude" placeholder="纬度（自动填入）" style="flex:1" />
                <el-input v-model="form.longitude" placeholder="经度（自动填入）" style="flex:1" />
                <el-button
                  size="small"
                  :type="geoStatus === 'ok' ? 'success' : 'primary'"
                  :loading="geoStatus === 'loading'"
                  @click="autoLocate"
                  style="white-space:nowrap;flex-shrink:0"
                >
                  <el-icon v-if="geoStatus !== 'loading'"><Aim /></el-icon>
                  {{ geoStatus === 'ok' ? '重新定位' : '定位' }}
                </el-button>
              </div>
            </el-form-item>
            <el-form-item label="区域">
              <el-input v-model="form.district" placeholder="如：中山区、沙河口区" />
            </el-form-item>
            <el-form-item label="描述">
              <el-input v-model="form.description" type="textarea" :rows="2" placeholder="补充说明路面情况（可选）" />
            </el-form-item>
            <el-form-item label="联系方式">
              <el-input v-model="form.phone" placeholder="手机号，方便联系（可选）">
                <template #prefix><el-icon><Phone /></el-icon></template>
              </el-input>
            </el-form-item>
          </el-form>
        </div>

        <div style="display:flex;gap:8px;margin-top:8px">
          <el-button @click="step = 1" style="flex:1;border-radius:8px">
            <el-icon><ArrowLeft /></el-icon> 返回
          </el-button>
          <el-button
            type="primary" :loading="loading"
            @click="submitReport"
            style="flex:2;border-radius:8px"
          >
            <el-icon v-if="!loading"><Promotion /></el-icon>
            {{ loading ? '提交中...' : '提交上报' }}
          </el-button>
        </div>
      </div>

      <!-- Step 3: 完成 -->
      <div v-if="step === 3" class="success-state">
        <div class="success-icon">
          <el-icon :size="56" color="#52c41a"><CircleCheckFilled /></el-icon>
        </div>
        <h3>上报成功</h3>
        <p>感谢您的反馈，我们将尽快安排处理</p>
        <div v-if="form.latitude && form.longitude" class="coord-display">
          <el-icon color="#006EFF"><MapLocation /></el-icon>
          已记录坐标 {{ form.latitude }}, {{ form.longitude }}
        </div>
        <el-button type="primary" @click="reset" style="margin-top:20px;width:100%;border-radius:8px">
          继续上报
        </el-button>
      </div>

    </div>
  </div>
</template>

<style scoped>
.report-page {
  min-height: 100vh;
  background: #f0f2f5;
  display: flex;
  align-items: flex-start;
  justify-content: center;
  padding: 24px 16px;
}
.report-card {
  width: 100%;
  max-width: 480px;
  background: #fff;
  border-radius: 12px;
  box-shadow: 0 4px 24px rgba(0,0,0,0.08);
  padding: 24px;
}

.report-header { margin-bottom: 4px; }
.header-logo { display: flex; align-items: center; gap: 12px; }
.header-title { font-size: 17px; font-weight: 700; color: #1a2c52; }
.header-sub { font-size: 12px; color: #8898aa; margin-top: 2px; }

.upload-zone {
  background: #fafbfc;
  border: 1.5px dashed #c8d6e5;
  border-radius: 10px;
  min-height: 200px;
  display: flex;
  align-items: center;
  justify-content: center;
  cursor: pointer;
  overflow: hidden;
  transition: border-color 0.2s, background 0.2s;
}
.upload-zone:hover { border-color: #006EFF; background: #f0f6ff; }
.preview-img { width: 100%; max-height: 280px; object-fit: contain; }
.upload-hint { text-align: center; padding: 20px; }
.hint-main { font-size: 14px; color: #4a5568; margin: 10px 0 4px; }
.hint-sub { font-size: 12px; color: #a0aec0; margin: 0; }
.file-ready { display: flex; align-items: center; gap: 6px; font-size: 12px; color: #52c41a; margin-top: 8px; }

.det-result-box {
  border: 1px solid #e8edf3;
  border-radius: 8px;
  overflow: hidden;
  margin-bottom: 14px;
}
.ann-img { width: 100%; display: block; }
.det-summary { padding: 10px 12px; background: #fafbfc; }
.det-summary-title { display: flex; align-items: center; gap: 6px; font-size: 13px; font-weight: 600; color: #1a2c52; margin-bottom: 8px; }
.det-chips { display: flex; flex-wrap: wrap; gap: 4px; }

.location-section { background: #f8fafc; border: 1px solid #e8edf3; border-radius: 8px; padding: 14px; margin-bottom: 12px; }
.section-title { display: flex; align-items: center; gap: 6px; font-size: 13px; font-weight: 600; color: #1a2c52; margin-bottom: 12px; }
.geo-badge { margin-left: auto; font-size: 11px; display: flex; align-items: center; gap: 3px; padding: 2px 8px; border-radius: 10px; }
.geo-badge.loading { background: #e6f4ff; color: #1677ff; }
.geo-badge.ok { background: #f6ffed; color: #52c41a; }
.geo-badge.error { background: #fff1f0; color: #f5222d; }
.geo-badge.idle { display: none; }

.success-state { text-align: center; padding: 24px 0 12px; }
.success-icon { margin-bottom: 12px; }
.success-state h3 { font-size: 20px; font-weight: 700; color: #1a2c52; margin: 0 0 8px; }
.success-state p { font-size: 13px; color: #8898aa; margin: 0; }
.coord-display { display: inline-flex; align-items: center; gap: 5px; font-size: 12px; color: #006EFF; background: #f0f6ff; border-radius: 20px; padding: 4px 12px; margin-top: 12px; }

.spin { animation: spin 1s linear infinite; }
@keyframes spin { to { transform: rotate(360deg); } }

:deep(.el-step__title) { font-size: 12px; }
:deep(.el-form-item__label) { color: #4a5568; font-size: 13px; }
:deep(.el-form-item) { margin-bottom: 12px; }
</style>
