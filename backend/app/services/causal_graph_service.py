"""
因果图谱服务
基于知识图谱数据构建因果关系图谱，支持时间序列推演
"""
import math
from typing import Dict, Any, List, Optional, Tuple
from dataclasses import dataclass, field
from enum import Enum
from ..utils.logger import get_logger

logger = get_logger('mirofish.causal')


class CausalEdgeType(str, Enum):
    """因果边类型"""
    PROMOTE = "promote"      # 促进关系
    INHIBIT = "inhibit"      # 抑制关系
    CORRELATE = "correlate"  # 关联关系


class CausalNodeType(str, Enum):
    """因果节点类型"""
    FACTOR = "factor"        # 影响因子
    EVENT = "event"          # 事件
    AGENT = "agent"          # 智能体
    TOPIC = "topic"          # 话题
    ENTITY = "entity"        # 实体


@dataclass
class CausalNode:
    """因果节点"""
    id: str
    name: str
    node_type: CausalNodeType
    influence: float = 0.5  # 影响力 0-1
    position: Tuple[float, float, float] = (0.0, 0.0, 0.0)
    metadata: Dict[str, Any] = field(default_factory=dict)
    time_series: List[Dict[str, Any]] = field(default_factory=list)
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "node_type": self.node_type.value,
            "influence": self.influence,
            "position": list(self.position),
            "metadata": self.metadata,
            "time_series": self.time_series,
        }


@dataclass
class CausalEdge:
    """因果边"""
    id: str
    source: str
    target: str
    edge_type: CausalEdgeType
    strength: float = 0.5  # 强度 0-1
    delay: int = 0  # 传导延迟（时间步）
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "source": self.source,
            "target": self.target,
            "edge_type": self.edge_type.value,
            "strength": self.strength,
            "delay": self.delay,
            "metadata": self.metadata,
        }


@dataclass
class CausalGraphData:
    """因果图谱数据结构"""
    graph_id: str
    nodes: List[CausalNode] = field(default_factory=list)
    edges: List[CausalEdge] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)
    time_steps: int = 10  # 总时间步数
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "graph_id": self.graph_id,
            "nodes": [n.to_dict() for n in self.nodes],
            "edges": [e.to_dict() for e in self.edges],
            "metadata": self.metadata,
            "time_steps": self.time_steps,
            "node_count": len(self.nodes),
            "edge_count": len(self.edges),
        }


class CausalGraphService:
    """
    因果图谱服务
    基于知识图谱数据构建因果关系图谱，支持动态推演
    """
    
    def __init__(self):
        self._graphs: Dict[str, CausalGraphData] = {}
    
    def build_causal_graph(
        self,
        graph_id: str,
        graph_data: Dict[str, Any],
        level_depth: int = 3,
        include_agent_groups: bool = True
    ) -> CausalGraphData:
        """
        从知识图谱数据构建因果图谱
        
        Args:
            graph_id: 图谱ID
            graph_data: 知识图谱数据（包含nodes和edges）
            level_depth: 因果层级深度
            include_agent_groups: 是否包含Agent分组
            
        Returns:
            CausalGraphData
        """
        logger.info(f"构建因果图谱: graph_id={graph_id}, depth={level_depth}")
        
        nodes_data = graph_data.get("nodes", [])
        edges_data = graph_data.get("edges", [])
        
        # 构建因果节点
        causal_nodes = self._build_causal_nodes(nodes_data, include_agent_groups)
        
        # 构建因果边
        causal_edges = self._build_causal_edges(edges_data, nodes_data)
        
        # 计算节点影响力
        self._calculate_influence(causal_nodes, causal_edges)
        
        # 生成时间序列数据
        time_steps = 10
        self._generate_time_series(causal_nodes, causal_edges, time_steps)
        
        # 创建因果图谱
        causal_graph = CausalGraphData(
            graph_id=graph_id,
            nodes=causal_nodes,
            edges=causal_edges,
            metadata={
                "source_graph_id": graph_id,
                "level_depth": level_depth,
                "include_agent_groups": include_agent_groups,
                "build_time": self._get_current_timestamp(),
            },
            time_steps=time_steps,
        )
        
        self._graphs[graph_id] = causal_graph
        
        logger.info(f"因果图谱构建完成: {len(causal_nodes)} 节点, {len(causal_edges)} 边")
        
        return causal_graph
    
    def _build_causal_nodes(
        self, 
        nodes_data: List[Dict], 
        include_agent_groups: bool
    ) -> List[CausalNode]:
        """从知识图谱节点构建因果节点"""
        causal_nodes = []
        
        for node in nodes_data:
            # 确定节点类型
            labels = node.get("labels", [])
            node_type = self._determine_node_type(labels)
            
            # 计算初始影响力（基于节点属性和连接数）
            influence = self._calculate_initial_influence(node)
            
            causal_node = CausalNode(
                id=node.get("uuid", node.get("id", "")),
                name=node.get("name", "Unknown"),
                node_type=node_type,
                influence=influence,
                metadata={
                    "labels": labels,
                    "summary": node.get("summary", ""),
                    "attributes": node.get("attributes", {}),
                    "created_at": node.get("created_at", ""),
                }
            )
            
            causal_nodes.append(causal_node)
        
        return causal_nodes
    
    def _build_causal_edges(
        self, 
        edges_data: List[Dict],
        nodes_data: List[Dict]
    ) -> List[CausalEdge]:
        """从知识图谱边构建因果边"""
        # 创建节点名称映射
        node_map = {}
        for node in nodes_data:
            node_id = node.get("uuid", node.get("id", ""))
            node_map[node_id] = node
        
        causal_edges = []
        
        for edge in edges_data:
            source_id = edge.get("source_node_uuid", edge.get("source", ""))
            target_id = edge.get("target_node_uuid", edge.get("target", ""))
            
            # 跳过无效边
            if not source_id or not target_id or source_id == target_id:
                continue
            
            # 确定因果边类型
            edge_name = edge.get("name", edge.get("fact_type", ""))
            edge_type = self._determine_edge_type(edge_name, edge.get("fact", ""))
            
            # 计算边强度
            strength = self._calculate_edge_strength(edge)
            
            # 计算传导延迟
            delay = self._calculate_propagation_delay(edge)
            
            causal_edge = CausalEdge(
                id=edge.get("uuid", edge.get("id", f"{source_id}-{target_id}")),
                source=source_id,
                target=target_id,
                edge_type=edge_type,
                strength=strength,
                delay=delay,
                metadata={
                    "name": edge_name,
                    "fact": edge.get("fact", ""),
                    "fact_type": edge.get("fact_type", ""),
                    "attributes": edge.get("attributes", {}),
                    "created_at": edge.get("created_at", ""),
                    "source_name": edge.get("source_node_name", node_map.get(source_id, {}).get("name", "")),
                    "target_name": edge.get("target_node_name", node_map.get(target_id, {}).get("name", "")),
                }
            )
            
            causal_edges.append(causal_edge)
        
        return causal_edges
    
    def _determine_node_type(self, labels: List[str]) -> CausalNodeType:
        """根据标签确定节点类型"""
        label_set = set(labels)
        
        # Agent类型
        agent_keywords = {"Agent", "Person", "User", "Character"}
        if any(k.lower() in [l.lower() for l in label_set] for k in agent_keywords):
            return CausalNodeType.AGENT
        
        # 事件类型
        event_keywords = {"Event", "Incident", "Happening"}
        if any(k.lower() in [l.lower() for l in label_set] for k in event_keywords):
            return CausalNodeType.EVENT
        
        # 话题类型
        topic_keywords = {"Topic", "Theme", "Subject"}
        if any(k.lower() in [l.lower() for l in label_set] for k in topic_keywords):
            return CausalNodeType.TOPIC
        
        # 影响因子类型
        factor_keywords = {"Factor", "Variable", "Parameter"}
        if any(k.lower() in [l.lower() for l in label_set] for k in factor_keywords):
            return CausalNodeType.FACTOR
        
        # 默认实体类型
        return CausalNodeType.ENTITY
    
    def _determine_edge_type(self, edge_name: str, fact: str) -> CausalEdgeType:
        """根据边名称和事实确定因果类型"""
        text = f"{edge_name} {fact}".lower()
        
        # 抑制关系关键词
        inhibit_keywords = [
            "inhibit", "suppress", "reduce", "decrease", "prevent",
            "block", "hinder", "impede", "restrict", "limit",
            "抑制", "减少", "降低", "阻止", "阻碍", "限制",
            "negative", "反对", "削弱"
        ]
        
        # 促进关系关键词
        promote_keywords = [
            "promote", "increase", "enhance", "boost", "stimulate",
            "cause", "lead", "trigger", "result", "affect",
            "促进", "增加", "提升", "导致", "引发", "影响",
            "positive", "支持", "增强"
        ]
        
        # 检查抑制关系
        for keyword in inhibit_keywords:
            if keyword in text:
                return CausalEdgeType.INHIBIT
        
        # 检查促进关系
        for keyword in promote_keywords:
            if keyword in text:
                return CausalEdgeType.PROMOTE
        
        # 默认关联关系
        return CausalEdgeType.CORRELATE
    
    def _calculate_initial_influence(self, node: Dict) -> float:
        """计算节点初始影响力"""
        influence = 0.3  # 基础影响力
        
        # 根据属性调整
        attributes = node.get("attributes", {})
        
        # 如果有粉丝数/关注者等属性，增加影响力
        for key in ["followers", "fans", "influence", "weight", "importance"]:
            if key in attributes:
                try:
                    value = float(attributes[key])
                    influence = min(1.0, influence + value * 0.1)
                except (ValueError, TypeError):
                    pass
        
        # 根据摘要长度调整（信息越丰富，影响力可能越大）
        summary = node.get("summary", "")
        if summary:
            influence = min(1.0, influence + len(summary) * 0.0001)
        
        return influence
    
    def _calculate_edge_strength(self, edge: Dict) -> float:
        """计算边强度"""
        strength = 0.3  # 基础强度
        
        # 根据事实长度调整
        fact = edge.get("fact", "")
        if fact:
            strength = min(1.0, strength + len(fact) * 0.0002)
        
        # 根据属性调整
        attributes = edge.get("attributes", {})
        for key in ["strength", "weight", "confidence", "importance"]:
            if key in attributes:
                try:
                    value = float(attributes[key])
                    strength = min(1.0, strength + value * 0.2)
                except (ValueError, TypeError):
                    pass
        
        return strength
    
    def _calculate_propagation_delay(self, edge: Dict) -> int:
        """计算传导延迟（时间步）"""
        # 基础延迟
        delay = 1
        
        # 根据边类型调整
        edge_name = edge.get("name", "").lower()
        
        # 快速传播的关系
        fast_keywords = ["spread", "viral", "trend", "传播", "扩散", "病毒"]
        if any(k in edge_name for k in fast_keywords):
            delay = 0
        
        # 慢速传播的关系
        slow_keywords = ["gradual", "slow", "cumulative", "逐渐", "累积", "慢慢"]
        if any(k in edge_name for k in slow_keywords):
            delay = 3
        
        return delay
    
    def _calculate_influence(self, nodes: List[CausalNode], edges: List[CausalEdge]):
        """基于PageRank思想计算节点影响力"""
        if not nodes or not edges:
            return
        
        # 构建邻接表
        node_map = {n.id: n for n in nodes}
        out_edges = {n.id: [] for n in nodes}
        in_edges = {n.id: [] for n in nodes}
        
        for edge in edges:
            if edge.source in out_edges and edge.target in in_edges:
                out_edges[edge.source].append(edge)
                in_edges[edge.target].append(edge)
        
        # 迭代计算影响力（类似PageRank）
        damping = 0.85
        iterations = 20
        
        for _ in range(iterations):
            new_influences = {}
            
            for node in nodes:
                # 基础影响力
                base_influence = (1 - damping) / len(nodes)
                
                # 从入边获得的影响力
                incoming_influence = 0.0
                for edge in in_edges[node.id]:
                    source_node = node_map.get(edge.source)
                    if source_node and len(out_edges[edge.source]) > 0:
                        # 促进关系增加影响力，抑制关系减少影响力
                        factor = 1.0 if edge.edge_type == CausalEdgeType.PROMOTE else -0.5
                        if edge.edge_type == CausalEdgeType.CORRELATE:
                            factor = 0.3
                        
                        incoming_influence += (
                            source_node.influence * edge.strength * factor 
                            / len(out_edges[edge.source])
                        )
                
                new_influences[node.id] = base_influence + damping * incoming_influence
            
            # 归一化到 0-1 范围
            max_influence = max(new_influences.values()) if new_influences else 1.0
            min_influence = min(new_influences.values()) if new_influences else 0.0
            
            for node in nodes:
                if max_influence > min_influence:
                    normalized = (new_influences[node.id] - min_influence) / (max_influence - min_influence)
                else:
                    normalized = 0.5
                node.influence = max(0.1, min(1.0, normalized))
    
    def _generate_time_series(
        self, 
        nodes: List[CausalNode], 
        edges: List[CausalEdge],
        time_steps: int
    ):
        """生成时间序列数据（模拟因果传导）"""
        if not nodes:
            return
        
        node_map = {n.id: n for n in nodes}
        
        # 构建邻接表
        out_edges = {n.id: [] for n in nodes}
        for edge in edges:
            if edge.source in out_edges:
                out_edges[edge.source].append(edge)
        
        # 初始化每个节点的时间序列
        for node in nodes:
            # 初始激活值（基于影响力）
            initial_value = node.influence * 0.3
            node.time_series = [
                {"time_step": 0, "value": initial_value, "active": initial_value > 0.2}
            ]
        
        # 模拟因果传导
        for t in range(1, time_steps):
            # 计算每个节点在当前时间步的值
            current_values = {}
            
            for node in nodes:
                # 基础值（衰减）
                base_value = node.time_series[-1]["value"] * 0.9
                
                # 从入边接收的影响
                incoming_effect = 0.0
                
                for edge in edges:
                    if edge.target == node.id:
                        source_node = node_map.get(edge.source)
                        if source_node and len(source_node.time_series) > edge.delay:
                            # 获取延迟后的源节点值
                            source_value = source_node.time_series[-(edge.delay + 1)]["value"]
                            
                            # 根据边类型计算影响
                            if edge.edge_type == CausalEdgeType.PROMOTE:
                                effect = source_value * edge.strength * 0.3
                            elif edge.edge_type == CausalEdgeType.INHIBIT:
                                effect = -source_value * edge.strength * 0.3
                            else:  # CORRELATE
                                effect = source_value * edge.strength * 0.1
                            
                            incoming_effect += effect
                
                # 计算当前值
                current_value = base_value + incoming_effect
                current_value = max(0.0, min(1.0, current_value))
                
                current_values[node.id] = current_value
            
            # 更新时间序列
            for node in nodes:
                value = current_values.get(node.id, node.time_series[-1]["value"])
                node.time_series.append({
                    "time_step": t,
                    "value": value,
                    "active": value > 0.2
                })
    
    def get_causal_graph(self, graph_id: str) -> Optional[CausalGraphData]:
        """获取因果图谱"""
        return self._graphs.get(graph_id)
    
    def get_causal_graph_at_time(
        self, 
        graph_id: str, 
        time_step: int
    ) -> Optional[Dict[str, Any]]:
        """获取指定时间步的因果图谱状态"""
        graph = self._graphs.get(graph_id)
        if not graph:
            return None
        
        # 限制时间步范围
        time_step = max(0, min(time_step, graph.time_steps - 1))
        
        # 构建该时间步的节点状态
        nodes_at_time = []
        for node in graph.nodes:
            time_data = node.time_series[time_step] if time_step < len(node.time_series) else node.time_series[-1]
            nodes_at_time.append({
                **node.to_dict(),
                "current_value": time_data["value"],
                "is_active": time_data["active"],
            })
        
        return {
            "graph_id": graph_id,
            "time_step": time_step,
            "nodes": nodes_at_time,
            "edges": [e.to_dict() for e in graph.edges],
            "metadata": graph.metadata,
        }
    
    def get_propagation_path(
        self,
        graph_id: str,
        source_id: str,
        target_id: str,
        max_depth: int = 5
    ) -> Optional[List[Dict[str, Any]]]:
        """获取从源节点到目标节点的因果传导路径"""
        graph = self._graphs.get(graph_id)
        if not graph:
            return None
        
        # BFS 找路径
        from collections import deque
        
        node_map = {n.id: n for n in graph.nodes}
        edge_map = {}
        for edge in graph.edges:
            key = (edge.source, edge.target)
            edge_map[key] = edge
        
        # BFS
        queue = deque([(source_id, [source_id])])
        visited = {source_id}
        
        while queue:
            current, path = queue.popleft()
            
            if current == target_id:
                # 构建路径详情
                path_details = []
                for i in range(len(path) - 1):
                    src, tgt = path[i], path[i + 1]
                    edge = edge_map.get((src, tgt))
                    if edge:
                        path_details.append({
                            "source": src,
                            "target": tgt,
                            "source_name": node_map.get(src, {}).name if src in node_map else src,
                            "target_name": node_map.get(tgt, {}).name if tgt in node_map else tgt,
                            "edge_type": edge.edge_type.value,
                            "strength": edge.strength,
                            "delay": edge.delay,
                        })
                
                return path_details
            
            if len(path) >= max_depth:
                continue
            
            # 找所有出边
            for edge in graph.edges:
                if edge.source == current and edge.target not in visited:
                    visited.add(edge.target)
                    queue.append((edge.target, path + [edge.target]))
        
        return None
    
    def _get_current_timestamp(self) -> str:
        """获取当前时间戳"""
        from datetime import datetime
        return datetime.now().isoformat()


# 全局单例
_causal_graph_service = None


def get_causal_graph_service() -> CausalGraphService:
    """获取因果图谱服务单例"""
    global _causal_graph_service
    if _causal_graph_service is None:
        _causal_graph_service = CausalGraphService()
    return _causal_graph_service
