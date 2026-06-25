import service, { requestWithRetry } from './index'

/**
 * 获取因果图谱数据
 * @param {String} graphId - 图谱ID
 * @param {Object} options - 配置选项
 * @param {Number} options.level_depth - 因果层级深度
 * @param {Boolean} options.include_agent_groups - 是否包含Agent分组
 * @param {Number} options.time_step - 指定时间步
 * @returns {Promise}
 */
export function getCausalGraph(graphId, options = {}) {
  const params = new URLSearchParams()
  
  if (options.level_depth !== undefined) {
    params.append('level_depth', options.level_depth)
  }
  if (options.include_agent_groups !== undefined) {
    params.append('include_agent_groups', options.include_agent_groups)
  }
  if (options.time_step !== undefined) {
    params.append('time_step', options.time_step)
  }
  
  const queryString = params.toString()
  const url = queryString 
    ? `/api/graph/${graphId}/causal-graph?${queryString}`
    : `/api/graph/${graphId}/causal-graph`
  
  return requestWithRetry(() =>
    service({
      url,
      method: 'get'
    })
  )
}

/**
 * 重新构建因果图谱
 * @param {String} graphId - 图谱ID
 * @param {Object} options - 配置选项
 * @returns {Promise}
 */
export function rebuildCausalGraph(graphId, options = {}) {
  return requestWithRetry(() =>
    service({
      url: `/api/graph/${graphId}/causal-graph/rebuild`,
      method: 'post',
      data: options
    })
  )
}

/**
 * 获取因果传导路径
 * @param {String} graphId - 图谱ID
 * @param {String} sourceId - 源节点ID
 * @param {String} targetId - 目标节点ID
 * @param {Number} maxDepth - 最大深度
 * @returns {Promise}
 */
export function getPropagationPath(graphId, sourceId, targetId, maxDepth = 5) {
  const params = new URLSearchParams()
  params.append('source_id', sourceId)
  params.append('target_id', targetId)
  params.append('max_depth', maxDepth)
  
  return requestWithRetry(() =>
    service({
      url: `/api/graph/${graphId}/causal-graph/propagation-path?${params.toString()}`,
      method: 'get'
    })
  )
}

/**
 * 根据任务ID获取因果图谱
 * @param {String} taskId - 任务ID
 * @param {Object} options - 配置选项
 * @returns {Promise}
 */
export function getTaskCausalGraph(taskId, options = {}) {
  const params = new URLSearchParams()
  
  if (options.level_depth !== undefined) {
    params.append('level_depth', options.level_depth)
  }
  if (options.include_agent_groups !== undefined) {
    params.append('include_agent_groups', options.include_agent_groups)
  }
  if (options.time_step !== undefined) {
    params.append('time_step', options.time_step)
  }
  
  const queryString = params.toString()
  const url = queryString 
    ? `/api/graph/tasks/${taskId}/causal-graph?${queryString}`
    : `/api/graph/tasks/${taskId}/causal-graph`
  
  return requestWithRetry(() =>
    service({
      url,
      method: 'get'
    })
  )
}
