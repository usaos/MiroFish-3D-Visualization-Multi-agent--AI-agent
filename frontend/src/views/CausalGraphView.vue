<template>
  <div class="causal-view">
    <!-- Header -->
    <header class="app-header">
      <div class="header-left">
        <div class="brand" @click="router.push('/')">MIROFISH</div>
        <div class="breadcrumb">
          <span class="breadcrumb-item" @click="goBack">{{ $t('causalGraph.backToProject') }}</span>
          <span class="breadcrumb-separator">/</span>
          <span class="breadcrumb-item active">{{ $t('causalGraph.title') }}</span>
        </div>
      </div>
      
      <div class="header-right">
        <LanguageSwitcher />
        <div class="step-divider"></div>
        <span class="status-indicator" :class="statusClass">
          <span class="dot"></span>
          {{ statusText }}
        </span>
      </div>
    </header>
    
    <!-- Main Content -->
    <main class="content-area">
      <CausalGraph3D 
        :graphId="graphId"
        :graphData="causalGraphData"
        :loading="loading"
        @refresh="refreshCausalGraph"
        @node-select="handleNodeSelect"
      />
    </main>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useI18n } from 'vue-i18n'
import CausalGraph3D from '../components/CausalGraph3D.vue'
import LanguageSwitcher from '../components/LanguageSwitcher.vue'
import { getCausalGraph, rebuildCausalGraph } from '../api/causalGraph'

const route = useRoute()
const router = useRouter()
const { t } = useI18n()

// 状态
const graphId = ref(route.params.graphId || '')
const loading = ref(false)
const error = ref('')
const causalGraphData = ref(null)

// 计算属性
const statusClass = computed(() => {
  if (error.value) return 'error'
  if (causalGraphData.value) return 'completed'
  return 'processing'
})

const statusText = computed(() => {
  if (error.value) return 'Error'
  if (causalGraphData.value) return 'Ready'
  if (loading.value) return 'Loading'
  return 'Initializing'
})

// 加载因果图谱
async function loadCausalGraph() {
  if (!graphId.value) return
  
  loading.value = true
  error.value = ''
  
  try {
    const res = await getCausalGraph(graphId.value)
    if (res.success) {
      causalGraphData.value = res.data
    } else {
      error.value = res.error || 'Failed to load causal graph'
    }
  } catch (err) {
    error.value = err.message
    console.error('Failed to load causal graph:', err)
  } finally {
    loading.value = false
  }
}

// 刷新因果图谱
async function refreshCausalGraph() {
  if (!graphId.value) return
  
  loading.value = true
  
  try {
    const res = await rebuildCausalGraph(graphId.value)
    if (res.success) {
      causalGraphData.value = res.data
    }
  } catch (err) {
    console.error('Failed to rebuild causal graph:', err)
  } finally {
    loading.value = false
  }
}

// 节点选择处理
function handleNodeSelect(node) {
  console.log('Selected node:', node)
}

// 返回项目
function goBack() {
  if (route.params.projectId) {
    router.push({ name: 'Process', params: { projectId: route.params.projectId } })
  } else {
    router.push('/')
  }
}

onMounted(() => {
  loadCausalGraph()
})
</script>

<style scoped>
.causal-view {
  height: 100vh;
  display: flex;
  flex-direction: column;
  background: #fafafa;
  overflow: hidden;
  font-family: 'Space Grotesk', 'Noto Sans SC', system-ui, sans-serif;
}

/* Header */
.app-header {
  height: 60px;
  border-bottom: 1px solid #EAEAEA;
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 0 24px;
  background: #FFF;
  z-index: 100;
  position: relative;
}

.header-left {
  display: flex;
  align-items: center;
  gap: 24px;
}

.brand {
  font-family: 'JetBrains Mono', monospace;
  font-weight: 800;
  font-size: 18px;
  letter-spacing: 1px;
  cursor: pointer;
}

.breadcrumb {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 13px;
}

.breadcrumb-item {
  color: #666;
  cursor: pointer;
  transition: color 0.2s;
}

.breadcrumb-item:hover {
  color: #000;
}

.breadcrumb-item.active {
  color: #000;
  font-weight: 600;
  cursor: default;
}

.breadcrumb-separator {
  color: #ccc;
}

.header-right {
  display: flex;
  align-items: center;
  gap: 16px;
}

.step-divider {
  width: 1px;
  height: 14px;
  background-color: #E0E0E0;
}

.status-indicator {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 12px;
  color: #666;
  font-weight: 500;
}

.dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background: #CCC;
}

.status-indicator.processing .dot { 
  background: #FF5722; 
  animation: pulse 1s infinite; 
}

.status-indicator.completed .dot { 
  background: #4CAF50; 
}

.status-indicator.error .dot { 
  background: #F44336; 
}

@keyframes pulse { 
  50% { opacity: 0.5; } 
}

/* Content */
.content-area {
  flex: 1;
  position: relative;
  overflow: hidden;
}
</style>
