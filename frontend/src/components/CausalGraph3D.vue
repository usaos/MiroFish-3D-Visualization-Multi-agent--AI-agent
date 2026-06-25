<template>
  <div class="causal-graph-3d" ref="containerRef">
    <!-- 3D 画布 -->
    <canvas ref="canvasRef" class="three-canvas"></canvas>
    
    <!-- 顶部工具栏 -->
    <div class="toolbar top-toolbar">
      <div class="toolbar-left">
        <span class="panel-title">{{ $t('causalGraph.title') }}</span>
        <span class="node-count">{{ $t('causalGraph.nodes', { count: nodeCount }) }}</span>
        <span class="edge-count">{{ $t('causalGraph.edges', { count: edgeCount }) }}</span>
      </div>
      <div class="toolbar-right">
        <!-- 布局切换 -->
        <div class="layout-switcher">
          <button 
            v-for="layout in layouts" 
            :key="layout.key"
            class="layout-btn"
            :class="{ active: currentLayout === layout.key }"
            @click="switchLayout(layout.key)"
            :title="layout.label"
          >
            {{ layout.icon }}
          </button>
        </div>
        
        <div class="toolbar-divider"></div>
        
        <!-- 自动旋转 -->
        <button 
          class="tool-btn" 
          :class="{ active: autoRotate }"
          @click="toggleAutoRotate"
          :title="$t('causalGraph.autoRotate')"
        >
          ↻
        </button>
        
        <!-- 重置视角 -->
        <button 
          class="tool-btn" 
          @click="resetCamera"
          :title="$t('causalGraph.resetView')"
        >
          ⌂
        </button>
        
        <!-- 刷新 -->
        <button 
          class="tool-btn" 
          @click="refreshGraph"
          :disabled="loading"
          :title="$t('causalGraph.refresh')"
        >
          <span :class="{ 'spinning': loading }">↻</span>
        </button>
      </div>
    </div>
    
    <!-- 底部时间轴控制 -->
    <div class="timeline-control" v-if="showTimeline">
      <div class="timeline-header">
        <span class="timeline-title">{{ $t('causalGraph.timeAxis') }}</span>
        <span class="time-display">T: {{ currentTimeStep }} / {{ totalTimeSteps - 1 }}</span>
      </div>
      
      <div class="timeline-controls">
        <!-- 播放控制 -->
        <div class="play-controls">
          <button class="play-btn" @click="stepBackward" :title="$t('causalGraph.stepBack')">
            ⏮
          </button>
          <button class="play-btn play-main" @click="togglePlay" :title="isPlaying ? $t('causalGraph.pause') : $t('causalGraph.play')">
            {{ isPlaying ? '⏸' : '▶' }}
          </button>
          <button class="play-btn" @click="stepForward" :title="$t('causalGraph.stepForward')">
            ⏭
          </button>
        </div>
        
        <!-- 时间滑块 -->
        <div class="timeline-slider">
          <input 
            type="range" 
            :min="0" 
            :max="totalTimeSteps - 1" 
            :value="currentTimeStep"
            @input="onTimelineInput"
            @change="onTimelineChange"
            class="time-slider"
          />
          <div class="timeline-marks">
            <span v-for="i in totalTimeSteps" :key="i" class="timemark">
              {{ i - 1 }}
            </span>
          </div>
        </div>
        
        <!-- 播放速度 -->
        <div class="speed-control">
          <select v-model="playSpeed" class="speed-select">
            <option value="0.5">0.5x</option>
            <option value="1">1x</option>
            <option value="2">2x</option>
            <option value="4">4x</option>
          </select>
        </div>
      </div>
    </div>
    
    <!-- 图例 -->
    <div class="legend-panel">
      <div class="legend-title">{{ $t('causalGraph.legend') }}</div>
      
      <div class="legend-section">
        <div class="legend-subtitle">{{ $t('causalGraph.nodeTypes') }}</div>
        <div class="legend-item" v-for="type in nodeTypeLegend" :key="type.key">
          <span class="legend-dot" :style="{ background: type.color }"></span>
          <span class="legend-label">{{ type.label }}</span>
        </div>
      </div>
      
      <div class="legend-section">
        <div class="legend-subtitle">{{ $t('causalGraph.edgeTypes') }}</div>
        <div class="legend-item" v-for="type in edgeTypeLegend" :key="type.key">
          <span class="legend-line" :style="{ background: type.color }"></span>
          <span class="legend-label">{{ type.label }}</span>
        </div>
      </div>
    </div>
    
    <!-- 节点详情面板 -->
    <div class="detail-panel" v-if="selectedNode">
      <div class="detail-header">
        <span class="detail-title">{{ $t('causalGraph.nodeDetail') }}</span>
        <button class="detail-close" @click="selectedNode = null">×</button>
      </div>
      
      <div class="detail-content">
        <div class="detail-row">
          <span class="detail-label">{{ $t('causalGraph.name') }}:</span>
          <span class="detail-value">{{ selectedNode.name }}</span>
        </div>
        
        <div class="detail-row">
          <span class="detail-label">{{ $t('causalGraph.type') }}:</span>
          <span class="detail-type-badge" :style="{ background: getNodeTypeColor(selectedNode.node_type) }">
            {{ getNodeTypeLabel(selectedNode.node_type) }}
          </span>
        </div>
        
        <div class="detail-row">
          <span class="detail-label">{{ $t('causalGraph.influence') }}:</span>
          <div class="influence-bar">
            <div class="influence-fill" :style="{ width: (selectedNode.influence * 100) + '%' }"></div>
          </div>
          <span class="influence-value">{{ (selectedNode.influence * 100).toFixed(1) }}%</span>
        </div>
        
        <div class="detail-row" v-if="selectedNode.current_value !== undefined">
          <span class="detail-label">{{ $t('causalGraph.currentValue') }}:</span>
          <div class="value-bar">
            <div class="value-fill" :style="{ width: (selectedNode.current_value * 100) + '%' }"></div>
          </div>
          <span class="value-value">{{ (selectedNode.current_value * 100).toFixed(1) }}%</span>
        </div>
        
        <div class="detail-section" v-if="selectedNode.metadata?.summary">
          <div class="section-title">{{ $t('causalGraph.summary') }}:</div>
          <div class="summary-text">{{ selectedNode.metadata.summary }}</div>
        </div>
        
        <div class="detail-section" v-if="selectedNode.metadata?.labels?.length">
          <div class="section-title">{{ $t('causalGraph.labels') }}:</div>
          <div class="labels-list">
            <span v-for="label in selectedNode.metadata.labels" :key="label" class="label-tag">
              {{ label }}
            </span>
          </div>
        </div>
      </div>
    </div>
    
    <!-- 加载状态 -->
    <div class="loading-overlay" v-if="loading">
      <div class="loading-spinner"></div>
      <span class="loading-text">{{ $t('common.loading') }}</span>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted, onUnmounted, computed, watch, nextTick } from 'vue'
import { useI18n } from 'vue-i18n'
import * as THREE from 'three'
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js'
import * as d3 from 'd3-force-3d'
import * as TWEEN from '@tweenjs/tween.js'
import { getCausalGraph } from '../api/causalGraph'

const { t } = useI18n()

// Props
const props = defineProps({
  graphId: {
    type: String,
    default: ''
  },
  graphData: {
    type: Object,
    default: null
  },
  loading: {
    type: Boolean,
    default: false
  },
  showTimeline: {
    type: Boolean,
    default: true
  }
})

// Emits
const emit = defineEmits(['refresh', 'node-select'])

// Refs
const containerRef = ref(null)
const canvasRef = ref(null)

// Three.js 相关
let scene = null
let camera = null
let renderer = null
let controls = null
let animationId = null
let nodesGroup = null
let edgesGroup = null
let particlesGroup = null

// 数据状态
const causalGraphData = ref(null)
const nodeCount = computed(() => causalGraphData.value?.node_count || 0)
const edgeCount = computed(() => causalGraphData.value?.edge_count || 0)
const totalTimeSteps = computed(() => causalGraphData.value?.time_steps || 10)

// 交互状态
const currentLayout = ref('force')
const autoRotate = ref(false)
const selectedNode = ref(null)
const isPlaying = ref(false)
const currentTimeStep = ref(0)
const playSpeed = ref(1)

// 布局选项
const layouts = [
  { key: 'force', label: '力导向布局', icon: '◉' },
  { key: 'hierarchical', label: '层级布局', icon: '▤' },
  { key: 'radial', label: '径向布局', icon: '◎' }
]

// 节点类型图例
const nodeTypeLegend = computed(() => [
  { key: 'agent', label: t('causalGraph.typeAgent'), color: '#4A90D9' },
  { key: 'event', label: t('causalGraph.typeEvent'), color: '#E74C3C' },
  { key: 'topic', label: t('causalGraph.typeTopic'), color: '#9B59B6' },
  { key: 'factor', label: t('causalGraph.typeFactor'), color: '#2ECC71' },
  { key: 'entity', label: t('causalGraph.typeEntity'), color: '#F39C12' }
])

// 边类型图例
const edgeTypeLegend = computed(() => [
  { key: 'promote', label: t('causalGraph.typePromote'), color: '#2ECC71' },
  { key: 'inhibit', label: t('causalGraph.typeInhibit'), color: '#E74C3C' },
  { key: 'correlate', label: t('causalGraph.typeCorrelate'), color: '#95A5A6' }
])

// 节点颜色映射
const nodeTypeColors = {
  agent: 0x4A90D9,
  event: 0xE74C3C,
  topic: 0x9B59B6,
  factor: 0x2ECC71,
  entity: 0xF39C12
}

// 边颜色映射
const edgeTypeColors = {
  promote: 0x2ECC71,
  inhibit: 0xE74C3C,
  correlate: 0x95A5A6
}

// 获取节点类型颜色
function getNodeTypeColor(type) {
  const colorMap = {
    agent: '#4A90D9',
    event: '#E74C3C',
    topic: '#9B59B6',
    factor: '#2ECC71',
    entity: '#F39C12'
  }
  return colorMap[type] || '#95A5A6'
}

// 获取节点类型标签
function getNodeTypeLabel(type) {
  const labelMap = {
    agent: 'Agent',
    event: 'Event',
    topic: 'Topic',
    factor: 'Factor',
    entity: 'Entity'
  }
  return labelMap[type] || type
}

// 初始化 Three.js 场景
function initThree() {
  if (!containerRef.value || !canvasRef.value) return
  
  const container = containerRef.value
  const width = container.clientWidth
  const height = container.clientHeight
  
  // 创建场景
  scene = new THREE.Scene()
  scene.background = new THREE.Color(0xfafafa)
  scene.fog = new THREE.Fog(0xfafafa, 500, 2000)
  
  // 创建相机
  camera = new THREE.PerspectiveCamera(60, width / height, 0.1, 5000)
  camera.position.set(0, 100, 300)
  
  // 创建渲染器
  renderer = new THREE.WebGLRenderer({
    canvas: canvasRef.value,
    antialias: true,
    alpha: true
  })
  renderer.setSize(width, height)
  renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2))
  renderer.shadowMap.enabled = true
  renderer.shadowMap.type = THREE.PCFSoftShadowMap
  
  // 创建控制器
  controls = new OrbitControls(camera, renderer.domElement)
  controls.enableDamping = true
  controls.dampingFactor = 0.05
  controls.minDistance = 50
  controls.maxDistance = 1000
  controls.autoRotate = false
  controls.autoRotateSpeed = 0.5
  
  // 添加光源
  const ambientLight = new THREE.AmbientLight(0xffffff, 0.6)
  scene.add(ambientLight)
  
  const directionalLight = new THREE.DirectionalLight(0xffffff, 0.8)
  directionalLight.position.set(100, 200, 100)
  directionalLight.castShadow = true
  directionalLight.shadow.mapSize.width = 2048
  directionalLight.shadow.mapSize.height = 2048
  scene.add(directionalLight)
  
  const pointLight = new THREE.PointLight(0x4A90D9, 0.3, 500)
  pointLight.position.set(-100, 100, -100)
  scene.add(pointLight)
  
  // 创建组
  nodesGroup = new THREE.Group()
  edgesGroup = new THREE.Group()
  particlesGroup = new THREE.Group()
  
  scene.add(edgesGroup)
  scene.add(nodesGroup)
  scene.add(particlesGroup)
  
  // 添加网格地面
  const gridHelper = new THREE.GridHelper(500, 50, 0xe0e0e0, 0xf0f0f0)
  gridHelper.position.y = -100
  scene.add(gridHelper)
  
  // 射线检测
  const raycaster = new THREE.Raycaster()
  const mouse = new THREE.Vector2()
  
  // 点击事件
  function onCanvasClick(event) {
    const rect = canvasRef.value.getBoundingClientRect()
    mouse.x = ((event.clientX - rect.left) / rect.width) * 2 - 1
    mouse.y = -((event.clientY - rect.top) / rect.height) * 2 + 1
    
    raycaster.setFromCamera(mouse, camera)
    const intersects = raycaster.intersectObjects(nodesGroup.children, true)
    
    if (intersects.length > 0) {
      const clickedObject = intersects[0].object
      const nodeData = clickedObject.userData.nodeData
      
      if (nodeData) {
        selectedNode.value = nodeData
        emit('node-select', nodeData)
        
        // 高亮效果
        highlightNode(clickedObject)
      }
    } else {
      selectedNode.value = null
      clearHighlight()
    }
  }
  
  canvasRef.value.addEventListener('click', onCanvasClick)
  
  // 窗口大小变化
  window.addEventListener('resize', onWindowResize)
  
  // 开始动画循环
  animate()
}

// 窗口大小变化处理
function onWindowResize() {
  if (!containerRef.value || !camera || !renderer) return
  
  const width = containerRef.value.clientWidth
  const height = containerRef.value.clientHeight
  
  camera.aspect = width / height
  camera.updateProjectionMatrix()
  renderer.setSize(width, height)
}

// 动画循环
function animate() {
  animationId = requestAnimationFrame(animate)
  
  // 更新 TWEEN
  TWEEN.update()
  
  // 更新控制器
  if (controls) {
    controls.autoRotate = autoRotate.value
    controls.update()
  }
  
  // 更新粒子动画
  updateParticles()
  
  // 渲染
  if (renderer && scene && camera) {
    renderer.render(scene, camera)
  }
}

// 创建节点
function createNodes(nodes) {
  if (!nodesGroup) return
  
  // 清空现有节点
  while (nodesGroup.children.length > 0) {
    const child = nodesGroup.children[0]
    nodesGroup.remove(child)
    if (child.geometry) child.geometry.dispose()
    if (child.material) {
      if (Array.isArray(child.material)) {
        child.material.forEach(m => m.dispose())
      } else {
        child.material.dispose()
      }
    }
  }
  
  nodes.forEach((node, index) => {
    const color = nodeTypeColors[node.node_type] || 0x95A5A6
    const size = 5 + node.influence * 15
    
    // 创建球体几何体
    const geometry = new THREE.SphereGeometry(size, 32, 32)
    const material = new THREE.MeshPhongMaterial({
      color: color,
      shininess: 100,
      transparent: true,
      opacity: 0.9
    })
    
    const sphere = new THREE.Mesh(geometry, material)
    sphere.castShadow = true
    sphere.receiveShadow = true
    
    // 设置初始位置
    if (node.position && node.position.length === 3) {
      sphere.position.set(...node.position)
    } else {
      // 随机初始位置
      sphere.position.set(
        (Math.random() - 0.5) * 200,
        (Math.random() - 0.5) * 200,
        (Math.random() - 0.5) * 200
      )
    }
    
    // 存储节点数据
    sphere.userData.nodeData = node
    sphere.userData.originalColor = color
    sphere.userData.baseSize = size
    
    // 添加发光效果
    const glowGeometry = new THREE.SphereGeometry(size * 1.2, 32, 32)
    const glowMaterial = new THREE.MeshBasicMaterial({
      color: color,
      transparent: true,
      opacity: 0.2,
      side: THREE.BackSide
    })
    const glow = new THREE.Mesh(glowGeometry, glowMaterial)
    sphere.add(glow)
    
    // 添加标签（使用精灵）
    const canvas = document.createElement('canvas')
    const context = canvas.getContext('2d')
    canvas.width = 256
    canvas.height = 64
    
    context.fillStyle = 'rgba(0, 0, 0, 0.7)'
    context.roundRect(0, 0, 256, 64, 8)
    context.fill()
    
    context.fillStyle = '#ffffff'
    context.font = 'bold 20px Arial'
    context.textAlign = 'center'
    context.textBaseline = 'middle'
    context.fillText(node.name.substring(0, 12), 128, 32)
    
    const texture = new THREE.CanvasTexture(canvas)
    const spriteMaterial = new THREE.SpriteMaterial({
      map: texture,
      transparent: true
    })
    const sprite = new THREE.Sprite(spriteMaterial)
    sprite.position.y = size + 15
    sprite.scale.set(60, 15, 1)
    sprite.visible = false  // 默认隐藏，靠近时显示
    
    sphere.userData.labelSprite = sprite
    sphere.add(sprite)
    
    nodesGroup.add(sphere)
  })
}

// 创建边
function createEdges(edges, nodes) {
  if (!edgesGroup) return
  
  // 清空现有边
  while (edgesGroup.children.length > 0) {
    const child = edgesGroup.children[0]
    edgesGroup.remove(child)
    if (child.geometry) child.geometry.dispose()
    if (child.material) child.material.dispose()
  }
  
  // 创建节点位置映射
  const nodeMap = {}
  nodesGroup.children.forEach(mesh => {
    const nodeData = mesh.userData.nodeData
    if (nodeData) {
      nodeMap[nodeData.id] = mesh.position
    }
  })
  
  edges.forEach(edge => {
    const sourcePos = nodeMap[edge.source]
    const targetPos = nodeMap[edge.target]
    
    if (!sourcePos || !targetPos) return
    
    const color = edgeTypeColors[edge.edge_type] || 0x95A5A6
    const thickness = 0.5 + edge.strength * 3
    
    // 创建曲线
    const direction = new THREE.Vector3().subVectors(targetPos, sourcePos)
    const length = direction.length()
    
    // 计算中点（稍微向上弯曲）
    const midPoint = new THREE.Vector3().addVectors(sourcePos, targetPos).multiplyScalar(0.5)
    midPoint.y += length * 0.1
    
    const curve = new THREE.QuadraticBezierCurve3(sourcePos, midPoint, targetPos)
    const points = curve.getPoints(50)
    const geometry = new THREE.BufferGeometry().setFromPoints(points)
    
    const material = new THREE.LineBasicMaterial({
      color: color,
      transparent: true,
      opacity: 0.6,
      linewidth: thickness
    })
    
    const line = new THREE.Line(geometry, material)
    line.userData.edgeData = edge
    line.userData.curve = curve
    line.userData.sourceId = edge.source
    line.userData.targetId = edge.target
    
    edgesGroup.add(line)
    
    // 添加箭头
    addArrow(line, curve, color, edge.strength)
  })
}

// 添加箭头
function addArrow(line, curve, color, strength) {
  const arrowLength = 8 + strength * 8
  const arrowWidth = 4 + strength * 3
  
  // 在曲线末端创建箭头
  const endPoint = curve.getPoint(1)
  const tangent = curve.getTangent(1).normalize()
  
  const arrowGeometry = new THREE.ConeGeometry(arrowWidth, arrowLength, 8)
  const arrowMaterial = new THREE.MeshBasicMaterial({
    color: color,
    transparent: true,
    opacity: 0.8
  })
  
  const arrow = new THREE.Mesh(arrowGeometry, arrowMaterial)
  arrow.position.copy(endPoint)
  arrow.position.add(tangent.multiplyScalar(arrowLength / 2))
  arrow.lookAt(endPoint.clone().add(tangent))
  arrow.rotateX(Math.PI / 2)
  
  line.userData.arrow = arrow
  edgesGroup.add(arrow)
}

// 创建传导粒子
function createParticles() {
  if (!particlesGroup || !edgesGroup) return
  
  // 清空现有粒子
  while (particlesGroup.children.length > 0) {
    const child = particlesGroup.children[0]
    particlesGroup.remove(child)
    if (child.geometry) child.geometry.dispose()
    if (child.material) child.material.dispose()
  }
  
  // 为每条边创建粒子
  edgesGroup.children.forEach(line => {
    const edgeData = line.userData.edgeData
    if (!edgeData) return
    
    const curve = line.userData.curve
    if (!curve) return
    
    const color = edgeTypeColors[edgeData.edge_type] || 0x95A5A6
    const particleCount = Math.floor(1 + edgeData.strength * 3)
    
    for (let i = 0; i < particleCount; i++) {
      const geometry = new THREE.SphereGeometry(2, 8, 8)
      const material = new THREE.MeshBasicMaterial({
        color: color,
        transparent: true,
        opacity: 0.9
      })
      
      const particle = new THREE.Mesh(geometry, material)
      particle.userData.curve = curve
      particle.userData.progress = Math.random()
      particle.userData.speed = 0.002 + edgeData.strength * 0.005
      particle.userData.delay = edgeData.delay || 0
      
      particlesGroup.add(particle)
    }
  })
}

// 更新粒子动画
function updateParticles() {
  if (!particlesGroup) return
  
  particlesGroup.children.forEach(particle => {
    const curve = particle.userData.curve
    if (!curve) return
    
    // 更新进度
    particle.userData.progress += particle.userData.speed * playSpeed.value
    
    if (particle.userData.progress > 1) {
      particle.userData.progress = 0
    }
    
    // 计算位置
    const position = curve.getPoint(particle.userData.progress)
    particle.position.copy(position)
    
    // 根据进度调整透明度
    const opacity = Math.sin(particle.userData.progress * Math.PI) * 0.8 + 0.2
    particle.material.opacity = opacity
  })
}

// 力导向布局
function applyForceLayout(nodes, edges) {
  if (!nodesGroup || nodes.length === 0) return
  
  // 准备 d3 数据
  const d3Nodes = nodes.map(n => ({
    id: n.id,
    x: (Math.random() - 0.5) * 200,
    y: (Math.random() - 0.5) * 200,
    z: (Math.random() - 0.5) * 200,
    influence: n.influence
  }))
  
  const d3Links = edges.map(e => ({
    source: e.source,
    target: e.target,
    strength: e.strength
  }))
  
  // 创建力导向模拟
  const simulation = d3.forceSimulation(d3Nodes)
    .force('link', d3.forceLink(d3Links).id(d => d.id).distance(80).strength(d => d.strength * 0.5))
    .force('charge', d3.forceManyBody().strength(-200))
    .force('center', d3.forceCenter(0, 0, 0))
    .force('collision', d3.forceCollide().radius(d => 15 + d.influence * 10))
    .stop()
  
  // 运行模拟
  for (let i = 0; i < 100; i++) {
    simulation.tick()
  }
  
  // 更新节点位置（带动画）
  const nodeMap = {}
  nodesGroup.children.forEach(mesh => {
    const nodeData = mesh.userData.nodeData
    if (nodeData) {
      nodeMap[nodeData.id] = mesh
    }
  })
  
  d3Nodes.forEach(d3Node => {
    const mesh = nodeMap[d3Node.id]
    if (mesh) {
      new TWEEN.Tween(mesh.position)
        .to({ x: d3Node.x, y: d3Node.y, z: d3Node.z }, 1000)
        .easing(TWEEN.Easing.Cubic.InOut)
        .start()
    }
  })
}

// 层级布局
function applyHierarchicalLayout(nodes, edges) {
  if (!nodesGroup || nodes.length === 0) return
  
  // 构建入度统计
  const inDegree = {}
  const outEdges = {}
  
  nodes.forEach(n => {
    inDegree[n.id] = 0
    outEdges[n.id] = []
  })
  
  edges.forEach(e => {
    if (inDegree[e.target] !== undefined) {
      inDegree[e.target]++
    }
    if (outEdges[e.source]) {
      outEdges[e.source].push(e.target)
    }
  })
  
  // 拓扑排序分层
  const levels = []
  const visited = new Set()
  let currentLevel = Object.keys(inDegree).filter(id => inDegree[id] === 0)
  
  while (currentLevel.length > 0 && levels.length < 10) {
    levels.push(currentLevel)
    currentLevel.forEach(id => visited.add(id))
    
    const nextLevel = []
    currentLevel.forEach(id => {
      outEdges[id]?.forEach(target => {
        inDegree[target]--
        if (inDegree[target] === 0 && !visited.has(target)) {
          nextLevel.push(target)
        }
      })
    })
    
    currentLevel = nextLevel
  }
  
  // 添加剩余节点到最后一层
  const remaining = nodes.filter(n => !visited.has(n.id)).map(n => n.id)
  if (remaining.length > 0) {
    levels.push(remaining)
  }
  
  // 计算位置
  const nodeMap = {}
  nodesGroup.children.forEach(mesh => {
    const nodeData = mesh.userData.nodeData
    if (nodeData) {
      nodeMap[nodeData.id] = mesh
    }
  })
  
  const levelHeight = 60
  const maxLevelWidth = Math.max(...levels.map(l => l.length))
  
  levels.forEach((level, levelIndex) => {
    const y = (levels.length / 2 - levelIndex) * levelHeight
    
    level.forEach((nodeId, nodeIndex) => {
      const mesh = nodeMap[nodeId]
      if (mesh) {
        const x = (nodeIndex - (level.length - 1) / 2) * 50
        const z = (Math.random() - 0.5) * 20
        
        new TWEEN.Tween(mesh.position)
          .to({ x, y, z }, 1000)
          .easing(TWEEN.Easing.Cubic.InOut)
          .start()
      }
    })
  })
}

// 径向布局
function applyRadialLayout(nodes, edges) {
  if (!nodesGroup || nodes.length === 0) return
  
  // 计算节点度
  const degree = {}
  nodes.forEach(n => {
    degree[n.id] = 0
  })
  
  edges.forEach(e => {
    if (degree[e.source] !== undefined) degree[e.source]++
    if (degree[e.target] !== undefined) degree[e.target]++
  })
  
  // 按度排序，度高的在中心
  const sortedNodes = [...nodes].sort((a, b) => (degree[b.id] || 0) - (degree[a.id] || 0))
  
  const nodeMap = {}
  nodesGroup.children.forEach(mesh => {
    const nodeData = mesh.userData.nodeData
    if (nodeData) {
      nodeMap[nodeData.id] = mesh
    }
  })
  
  // 分层放置
  const rings = 5
  const ringRadius = 40
  
  sortedNodes.forEach((node, index) => {
    const mesh = nodeMap[node.id]
    if (!mesh) return
    
    // 计算所在环
    const ring = Math.min(Math.floor(Math.sqrt(index)), rings - 1)
    const ringNodes = sortedNodes.filter((_, i) => Math.floor(Math.sqrt(i)) === ring)
    const ringIndex = ringNodes.findIndex(n => n.id === node.id)
    
    const angle = (ringIndex / ringNodes.length) * Math.PI * 2
    const radius = ring * ringRadius + 20
    
    const x = Math.cos(angle) * radius
    const z = Math.sin(angle) * radius
    const y = (Math.random() - 0.5) * 20
    
    new TWEEN.Tween(mesh.position)
      .to({ x, y, z }, 1000)
      .easing(TWEEN.Easing.Cubic.InOut)
      .start()
  })
}

// 切换布局
function switchLayout(layoutKey) {
  currentLayout.value = layoutKey
  
  if (!causalGraphData.value) return
  
  const nodes = causalGraphData.value.nodes
  const edges = causalGraphData.value.edges
  
  switch (layoutKey) {
    case 'force':
      applyForceLayout(nodes, edges)
      break
    case 'hierarchical':
      applyHierarchicalLayout(nodes, edges)
      break
    case 'radial':
      applyRadialLayout(nodes, edges)
      break
  }
  
  // 延迟更新边和粒子
  setTimeout(() => {
    updateEdgesAndParticles()
  }, 1100)
}

// 更新边和粒子位置
function updateEdgesAndParticles() {
  if (!causalGraphData.value) return
  
  createEdges(causalGraphData.value.edges, causalGraphData.value.nodes)
  createParticles()
}

// 高亮节点
function highlightNode(clickedMesh) {
  // 重置所有节点
  nodesGroup.children.forEach(mesh => {
    if (mesh.material) {
      mesh.material.emissive = new THREE.Color(0x000000)
      mesh.material.opacity = 0.9
    }
  })
  
  // 高亮选中节点
  if (clickedMesh.material) {
    clickedMesh.material.emissive = new THREE.Color(0xffff00)
    clickedMesh.material.emissiveIntensity = 0.3
  }
  
  // 高亮关联的边
  const selectedId = clickedMesh.userData.nodeData?.id
  
  edgesGroup.children.forEach(line => {
    if (line.material) {
      const isConnected = line.userData.sourceId === selectedId || line.userData.targetId === selectedId
      line.material.opacity = isConnected ? 1 : 0.2
      
      if (line.userData.arrow) {
        line.userData.arrow.material.opacity = isConnected ? 1 : 0.2
      }
    }
  })
  
  // 高亮关联的节点
  const connectedIds = new Set([selectedId])
  edgesGroup.children.forEach(line => {
    if (line.userData.sourceId === selectedId) {
      connectedIds.add(line.userData.targetId)
    }
    if (line.userData.targetId === selectedId) {
      connectedIds.add(line.userData.sourceId)
    }
  })
  
  nodesGroup.children.forEach(mesh => {
    const nodeId = mesh.userData.nodeData?.id
    if (mesh.material && !connectedIds.has(nodeId)) {
      mesh.material.opacity = 0.3
    }
  })
}

// 清除高亮
function clearHighlight() {
  nodesGroup.children.forEach(mesh => {
    if (mesh.material) {
      mesh.material.emissive = new THREE.Color(0x000000)
      mesh.material.opacity = 0.9
    }
  })
  
  edgesGroup.children.forEach(line => {
    if (line.material) {
      line.material.opacity = 0.6
      if (line.userData.arrow) {
        line.userData.arrow.material.opacity = 0.8
      }
    }
  })
}

// 切换自动旋转
function toggleAutoRotate() {
  autoRotate.value = !autoRotate.value
}

// 重置相机
function resetCamera() {
  if (!camera || !controls) return
  
  new TWEEN.Tween(camera.position)
    .to({ x: 0, y: 100, z: 300 }, 1000)
    .easing(TWEEN.Easing.Cubic.InOut)
    .start()
  
  controls.target.set(0, 0, 0)
  controls.update()
}

// 刷新图谱
function refreshGraph() {
  emit('refresh')
}

// 时间轴控制
function togglePlay() {
  isPlaying.value = !isPlaying.value
}

function stepForward() {
  if (currentTimeStep.value < totalTimeSteps.value - 1) {
    currentTimeStep.value++
    updateTimeStepVisualization()
  }
}

function stepBackward() {
  if (currentTimeStep.value > 0) {
    currentTimeStep.value--
    updateTimeStepVisualization()
  }
}

function onTimelineInput(event) {
  currentTimeStep.value = parseInt(event.target.value)
}

function onTimelineChange(event) {
  currentTimeStep.value = parseInt(event.target.value)
  updateTimeStepVisualization()
}

// 更新时间步可视化
function updateTimeStepVisualization() {
  if (!causalGraphData.value || !nodesGroup) return
  
  const timeStep = currentTimeStep.value
  
  nodesGroup.children.forEach(mesh => {
    const nodeData = mesh.userData.nodeData
    if (!nodeData || !nodeData.time_series) return
    
    const timeData = nodeData.time_series[timeStep] || nodeData.time_series[nodeData.time_series.length - 1]
    
    if (timeData && mesh.material) {
      // 根据激活状态调整大小和颜色
      const scale = 0.8 + timeData.value * 0.4
      mesh.scale.set(scale, scale, scale)
      
      // 更新当前值到节点数据
      mesh.userData.nodeData = {
        ...nodeData,
        current_value: timeData.value,
        is_active: timeData.active
      }
    }
  })
  
  // 更新选中节点数据
  if (selectedNode.value) {
    const mesh = nodesGroup.children.find(m => m.userData.nodeData?.id === selectedNode.value.id)
    if (mesh) {
      selectedNode.value = mesh.userData.nodeData
    }
  }
}

// 播放循环
let playInterval = null

function startPlayback() {
  if (playInterval) return
  
  playInterval = setInterval(() => {
    if (currentTimeStep.value < totalTimeSteps.value - 1) {
      currentTimeStep.value++
      updateTimeStepVisualization()
    } else {
      currentTimeStep.value = 0
      updateTimeStepVisualization()
    }
  }, 1000 / playSpeed.value)
}

function stopPlayback() {
  if (playInterval) {
    clearInterval(playInterval)
    playInterval = null
  }
}

watch(isPlaying, (playing) => {
  if (playing) {
    startPlayback()
  } else {
    stopPlayback()
  }
})

watch(playSpeed, () => {
  if (isPlaying.value) {
    stopPlayback()
    startPlayback()
  }
})

// 加载因果图谱数据
async function loadCausalGraph() {
  if (!props.graphId && !props.graphData) return
  
  if (props.graphData) {
    causalGraphData.value = props.graphData
    renderGraph()
    return
  }
  
  try {
    const res = await getCausalGraph(props.graphId)
    if (res.success) {
      causalGraphData.value = res.data
      renderGraph()
    }
  } catch (error) {
    console.error('Failed to load causal graph:', error)
  }
}

// 渲染图谱
function renderGraph() {
  if (!causalGraphData.value || !scene) return
  
  const data = causalGraphData.value
  
  // 创建节点
  createNodes(data.nodes)
  
  // 应用初始布局
  switch (currentLayout.value) {
    case 'force':
      applyForceLayout(data.nodes, data.edges)
      break
    case 'hierarchical':
      applyHierarchicalLayout(data.nodes, data.edges)
      break
    case 'radial':
      applyRadialLayout(data.nodes, data.edges)
      break
  }
  
  // 延迟创建边和粒子（等待布局动画完成）
  setTimeout(() => {
    createEdges(data.edges, data.nodes)
    createParticles()
  }, 1100)
}

// 监听 graphId 变化
watch(() => props.graphId, () => {
  loadCausalGraph()
})

watch(() => props.graphData, () => {
  if (props.graphData) {
    causalGraphData.value = props.graphData
    renderGraph()
  }
})

// 生命周期
onMounted(() => {
  nextTick(() => {
    initThree()
    loadCausalGraph()
  })
})

onUnmounted(() => {
  stopPlayback()
  
  if (animationId) {
    cancelAnimationFrame(animationId)
  }
  
  if (renderer) {
    renderer.dispose()
  }
  
  window.removeEventListener('resize', onWindowResize)
})
</script>

<style scoped>
.causal-graph-3d {
  position: relative;
  width: 100%;
  height: 100%;
  background: #fafafa;
  overflow: hidden;
  font-family: 'Space Grotesk', 'Noto Sans SC', system-ui, sans-serif;
}

.three-canvas {
  width: 100%;
  height: 100%;
  display: block;
}

/* 工具栏 */
.toolbar {
  position: absolute;
  left: 0;
  right: 0;
  padding: 12px 16px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  z-index: 10;
  background: linear-gradient(to bottom, rgba(255,255,255,0.95), rgba(255,255,255,0));
}

.top-toolbar {
  top: 0;
}

.toolbar-left {
  display: flex;
  align-items: center;
  gap: 16px;
}

.panel-title {
  font-size: 14px;
  font-weight: 700;
  color: #000;
  letter-spacing: 0.5px;
}

.node-count,
.edge-count {
  font-size: 12px;
  color: #666;
  font-family: 'JetBrains Mono', monospace;
}

.toolbar-right {
  display: flex;
  align-items: center;
  gap: 8px;
}

.layout-switcher {
  display: flex;
  background: #f0f0f0;
  padding: 2px;
  border-radius: 6px;
  gap: 2px;
}

.layout-btn {
  width: 28px;
  height: 28px;
  border: none;
  background: transparent;
  border-radius: 4px;
  cursor: pointer;
  font-size: 14px;
  color: #666;
  transition: all 0.2s;
}

.layout-btn:hover {
  background: #e8e8e8;
}

.layout-btn.active {
  background: #fff;
  color: #000;
  box-shadow: 0 1px 3px rgba(0,0,0,0.1);
}

.toolbar-divider {
  width: 1px;
  height: 20px;
  background: #e0e0e0;
  margin: 0 4px;
}

.tool-btn {
  width: 32px;
  height: 32px;
  border: 1px solid #e0e0e0;
  background: #fff;
  border-radius: 6px;
  cursor: pointer;
  font-size: 14px;
  color: #333;
  transition: all 0.2s;
  display: flex;
  align-items: center;
  justify-content: center;
}

.tool-btn:hover {
  background: #f5f5f5;
  border-color: #ccc;
}

.tool-btn.active {
  background: #000;
  color: #fff;
  border-color: #000;
}

.tool-btn:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

.spinning {
  display: inline-block;
  animation: spin 1s linear infinite;
}

@keyframes spin {
  from { transform: rotate(0deg); }
  to { transform: rotate(360deg); }
}

/* 时间轴控制 */
.timeline-control {
  position: absolute;
  bottom: 16px;
  left: 50%;
  transform: translateX(-50%);
  width: 80%;
  max-width: 600px;
  background: rgba(255, 255, 255, 0.95);
  backdrop-filter: blur(10px);
  border-radius: 12px;
  padding: 12px 16px;
  box-shadow: 0 4px 20px rgba(0, 0, 0, 0.1);
  z-index: 10;
}

.timeline-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 8px;
}

.timeline-title {
  font-size: 12px;
  font-weight: 600;
  color: #333;
}

.time-display {
  font-size: 12px;
  font-family: 'JetBrains Mono', monospace;
  color: #666;
}

.timeline-controls {
  display: flex;
  align-items: center;
  gap: 12px;
}

.play-controls {
  display: flex;
  align-items: center;
  gap: 4px;
}

.play-btn {
  width: 28px;
  height: 28px;
  border: none;
  background: #f0f0f0;
  border-radius: 50%;
  cursor: pointer;
  font-size: 12px;
  color: #333;
  transition: all 0.2s;
  display: flex;
  align-items: center;
  justify-content: center;
}

.play-btn:hover {
  background: #e0e0e0;
}

.play-btn.play-main {
  width: 36px;
  height: 36px;
  background: #000;
  color: #fff;
  font-size: 14px;
}

.play-btn.play-main:hover {
  background: #333;
}

.timeline-slider {
  flex: 1;
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.time-slider {
  width: 100%;
  height: 4px;
  -webkit-appearance: none;
  appearance: none;
  background: #e0e0e0;
  border-radius: 2px;
  outline: none;
  cursor: pointer;
}

.time-slider::-webkit-slider-thumb {
  -webkit-appearance: none;
  appearance: none;
  width: 14px;
  height: 14px;
  background: #000;
  border-radius: 50%;
  cursor: pointer;
  transition: transform 0.2s;
}

.time-slider::-webkit-slider-thumb:hover {
  transform: scale(1.2);
}

.timeline-marks {
  display: flex;
  justify-content: space-between;
  padding: 0 7px;
}

.timemark {
  font-size: 10px;
  color: #999;
  font-family: 'JetBrains Mono', monospace;
}

.speed-control {
  display: flex;
  align-items: center;
}

.speed-select {
  padding: 4px 8px;
  border: 1px solid #e0e0e0;
  border-radius: 4px;
  font-size: 11px;
  background: #fff;
  cursor: pointer;
  font-family: 'JetBrains Mono', monospace;
}

/* 图例 */
.legend-panel {
  position: absolute;
  top: 60px;
  left: 16px;
  background: rgba(255, 255, 255, 0.95);
  backdrop-filter: blur(10px);
  border-radius: 8px;
  padding: 12px;
  box-shadow: 0 2px 10px rgba(0, 0, 0, 0.08);
  z-index: 10;
  min-width: 140px;
}

.legend-title {
  font-size: 12px;
  font-weight: 700;
  color: #000;
  margin-bottom: 10px;
}

.legend-section {
  margin-bottom: 10px;
}

.legend-section:last-child {
  margin-bottom: 0;
}

.legend-subtitle {
  font-size: 10px;
  color: #999;
  margin-bottom: 6px;
  text-transform: uppercase;
  letter-spacing: 0.5px;
}

.legend-item {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 4px;
}

.legend-item:last-child {
  margin-bottom: 0;
}

.legend-dot {
  width: 10px;
  height: 10px;
  border-radius: 50%;
}

.legend-line {
  width: 20px;
  height: 2px;
  border-radius: 1px;
}

.legend-label {
  font-size: 11px;
  color: #333;
}

/* 详情面板 */
.detail-panel {
  position: absolute;
  top: 60px;
  right: 16px;
  width: 280px;
  background: rgba(255, 255, 255, 0.98);
  backdrop-filter: blur(10px);
  border-radius: 12px;
  box-shadow: 0 4px 20px rgba(0, 0, 0, 0.12);
  z-index: 20;
  overflow: hidden;
}

.detail-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 12px 16px;
  border-bottom: 1px solid #f0f0f0;
}

.detail-title {
  font-size: 13px;
  font-weight: 700;
  color: #000;
}

.detail-close {
  width: 24px;
  height: 24px;
  border: none;
  background: transparent;
  cursor: pointer;
  font-size: 18px;
  color: #999;
  display: flex;
  align-items: center;
  justify-content: center;
  border-radius: 4px;
  transition: all 0.2s;
}

.detail-close:hover {
  background: #f0f0f0;
  color: #333;
}

.detail-content {
  padding: 12px 16px;
  max-height: 400px;
  overflow-y: auto;
}

.detail-row {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 10px;
}

.detail-label {
  font-size: 11px;
  color: #999;
  min-width: 60px;
}

.detail-value {
  font-size: 12px;
  color: #333;
  font-weight: 500;
  flex: 1;
}

.detail-type-badge {
  padding: 2px 8px;
  border-radius: 10px;
  font-size: 10px;
  color: #fff;
  font-weight: 600;
}

.influence-bar,
.value-bar {
  flex: 1;
  height: 6px;
  background: #f0f0f0;
  border-radius: 3px;
  overflow: hidden;
}

.influence-fill {
  height: 100%;
  background: linear-gradient(90deg, #4A90D9, #9B59B6);
  border-radius: 3px;
  transition: width 0.3s ease;
}

.value-fill {
  height: 100%;
  background: linear-gradient(90deg, #2ECC71, #F39C12);
  border-radius: 3px;
  transition: width 0.3s ease;
}

.influence-value,
.value-value {
  font-size: 11px;
  color: #666;
  font-family: 'JetBrains Mono', monospace;
  min-width: 45px;
  text-align: right;
}

.detail-section {
  margin-top: 12px;
  padding-top: 12px;
  border-top: 1px solid #f0f0f0;
}

.section-title {
  font-size: 11px;
  color: #999;
  margin-bottom: 6px;
}

.summary-text {
  font-size: 11px;
  color: #333;
  line-height: 1.5;
}

.labels-list {
  display: flex;
  flex-wrap: wrap;
  gap: 4px;
}

.label-tag {
  padding: 2px 8px;
  background: #f0f0f0;
  border-radius: 4px;
  font-size: 10px;
  color: #666;
}

/* 加载状态 */
.loading-overlay {
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  background: rgba(255, 255, 255, 0.8);
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  z-index: 100;
  gap: 12px;
}

.loading-spinner {
  width: 32px;
  height: 32px;
  border: 3px solid #f0f0f0;
  border-top-color: #000;
  border-radius: 50%;
  animation: spin 0.8s linear infinite;
}

.loading-text {
  font-size: 13px;
  color: #666;
}
</style>
