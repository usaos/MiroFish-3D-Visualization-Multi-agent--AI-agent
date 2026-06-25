"""
因果图谱相关API路由
提供3D因果可视化所需的数据接口
"""
import traceback
from flask import request, jsonify
from . import graph_bp
from ..config import Config
from ..services.graph_builder import GraphBuilderService
from ..services.causal_graph_service import get_causal_graph_service, CausalGraphService
from ..utils.logger import get_logger
from ..utils.locale import t

logger = get_logger('mirofish.api.causal')


@graph_bp.route('/<graph_id>/causal-graph', methods=['GET'])
def get_causal_graph(graph_id: str):
    """
    获取因果图谱数据
    
    参数：
        graph_id: 图谱ID
        level_depth: 因果层级深度（默认3）
        include_agent_groups: 是否包含Agent分组（默认true）
        time_step: 指定时间步（可选，不指定则返回完整时间序列）
        
    返回：
        {
            "success": true,
            "data": {
                "graph_id": "...",
                "nodes": [...],
                "edges": [...],
                "metadata": {...},
                "time_steps": 10
            }
        }
    """
    try:
        logger.info(f"获取因果图谱: graph_id={graph_id}")
        
        # 获取参数
        level_depth = request.args.get('level_depth', 3, type=int)
        include_agent_groups = request.args.get('include_agent_groups', 'true').lower() == 'true'
        time_step = request.args.get('time_step', None, type=int)
        
        # 获取因果图谱服务
        causal_service = get_causal_graph_service()
        
        # 检查是否已构建因果图谱
        causal_graph = causal_service.get_causal_graph(graph_id)
        
        if not causal_graph:
            # 需要从知识图谱构建因果图谱
            logger.info(f"构建新的因果图谱: graph_id={graph_id}")
            
            try:
                # 获取知识图谱数据
                graph_builder = GraphBuilderService(api_key=Config.ZEP_API_KEY)
                graph_data = graph_builder.get_graph_data(graph_id)
                
                if not graph_data or not graph_data.get("nodes"):
                    return jsonify({
                        "success": False,
                        "error": t('api.graphNotFound', id=graph_id)
                    }), 404
                
                # 构建因果图谱
                causal_graph = causal_service.build_causal_graph(
                    graph_id=graph_id,
                    graph_data=graph_data,
                    level_depth=level_depth,
                    include_agent_groups=include_agent_groups
                )
                
            except Exception as e:
                logger.error(f"构建因果图谱失败: {e}")
                return jsonify({
                    "success": False,
                    "error": f"Failed to build causal graph: {str(e)}",
                    "traceback": traceback.format_exc()
                }), 500
        
        # 返回数据
        if time_step is not None:
            # 返回指定时间步的数据
            result = causal_service.get_causal_graph_at_time(graph_id, time_step)
            return jsonify({
                "success": True,
                "data": result
            })
        else:
            # 返回完整因果图谱
            return jsonify({
                "success": True,
                "data": causal_graph.to_dict()
            })
        
    except Exception as e:
        logger.error(f"获取因果图谱失败: {e}")
        return jsonify({
            "success": False,
            "error": str(e),
            "traceback": traceback.format_exc()
        }), 500


@graph_bp.route('/<graph_id>/causal-graph/rebuild', methods=['POST'])
def rebuild_causal_graph(graph_id: str):
    """
    重新构建因果图谱
    
    请求（JSON）：
        {
            "level_depth": 3,
            "include_agent_groups": true
        }
        
    返回：
        {
            "success": true,
            "data": { ... }
        }
    """
    try:
        logger.info(f"重新构建因果图谱: graph_id={graph_id}")
        
        # 获取参数
        data = request.get_json() or {}
        level_depth = data.get('level_depth', 3)
        include_agent_groups = data.get('include_agent_groups', True)
        
        # 获取知识图谱数据
        graph_builder = GraphBuilderService(api_key=Config.ZEP_API_KEY)
        graph_data = graph_builder.get_graph_data(graph_id)
        
        if not graph_data or not graph_data.get("nodes"):
            return jsonify({
                "success": False,
                "error": t('api.graphNotFound', id=graph_id)
            }), 404
        
        # 构建因果图谱
        causal_service = get_causal_graph_service()
        causal_graph = causal_service.build_causal_graph(
            graph_id=graph_id,
            graph_data=graph_data,
            level_depth=level_depth,
            include_agent_groups=include_agent_groups
        )
        
        return jsonify({
            "success": True,
            "data": causal_graph.to_dict(),
            "message": t('api.causalGraphRebuilt')
        })
        
    except Exception as e:
        logger.error(f"重新构建因果图谱失败: {e}")
        return jsonify({
            "success": False,
            "error": str(e),
            "traceback": traceback.format_exc()
        }), 500


@graph_bp.route('/<graph_id>/causal-graph/propagation-path', methods=['GET'])
def get_propagation_path(graph_id: str):
    """
    获取因果传导路径
    
    参数：
        source_id: 源节点ID
        target_id: 目标节点ID
        max_depth: 最大深度（默认5）
        
    返回：
        {
            "success": true,
            "data": [
                {
                    "source": "...",
                    "target": "...",
                    "source_name": "...",
                    "target_name": "...",
                    "edge_type": "promote",
                    "strength": 0.8,
                    "delay": 1
                },
                ...
            ]
        }
    """
    try:
        source_id = request.args.get('source_id', '')
        target_id = request.args.get('target_id', '')
        max_depth = request.args.get('max_depth', 5, type=int)
        
        if not source_id or not target_id:
            return jsonify({
                "success": False,
                "error": "source_id and target_id are required"
            }), 400
        
        causal_service = get_causal_graph_service()
        
        # 确保因果图谱已构建
        if not causal_service.get_causal_graph(graph_id):
            # 尝试构建
            graph_builder = GraphBuilderService(api_key=Config.ZEP_API_KEY)
            graph_data = graph_builder.get_graph_data(graph_id)
            if graph_data and graph_data.get("nodes"):
                causal_service.build_causal_graph(graph_id, graph_data)
        
        path = causal_service.get_propagation_path(
            graph_id=graph_id,
            source_id=source_id,
            target_id=target_id,
            max_depth=max_depth
        )
        
        if path is None:
            return jsonify({
                "success": False,
                "error": "No propagation path found"
            }), 404
        
        return jsonify({
            "success": True,
            "data": path
        })
        
    except Exception as e:
        logger.error(f"获取传导路径失败: {e}")
        return jsonify({
            "success": False,
            "error": str(e),
            "traceback": traceback.format_exc()
        }), 500


@graph_bp.route('/tasks/<task_id>/causal-graph', methods=['GET'])
def get_task_causal_graph(task_id: str):
    """
    根据任务ID获取因果图谱（兼容方案中的接口格式）
    
    参数：
        task_id: 任务ID
        time_step: 时间步（可选）
        level_depth: 层级深度（默认3）
        include_agent_groups: 是否包含Agent分组（默认true）
    """
    try:
        # 从任务中获取graph_id
        from ..models.task import TaskManager
        task_manager = TaskManager()
        task = task_manager.get_task(task_id)
        
        if not task:
            return jsonify({
                "success": False,
                "error": t('api.taskNotFound', id=task_id)
            }), 404
        
        # 从任务结果或元数据中获取graph_id
        graph_id = None
        if task.result:
            graph_id = task.result.get('graph_id')
        if not graph_id and task.metadata:
            graph_id = task.metadata.get('graph_id')
        
        if not graph_id:
            return jsonify({
                "success": False,
                "error": "Graph ID not found in task"
            }), 404
        
        # 重定向到因果图谱接口
        return get_causal_graph(graph_id)
        
    except Exception as e:
        logger.error(f"获取任务因果图谱失败: {e}")
        return jsonify({
            "success": False,
            "error": str(e),
            "traceback": traceback.format_exc()
        }), 500
