# Changelog

All notable changes to this project will be documented in this file.

## [Unreleased]

### Added

#### 3D Causal Graph Visualization (New Feature)

- **Backend Causal Graph Service** (`backend/app/services/causal_graph_service.py`)
  - `CausalGraphService` - Core service for building and managing causal graphs
  - `CausalNodeType` enum: factor, event, agent, topic, entity
  - `CausalEdgeType` enum: promote, inhibit, correlate
  - `CausalNode`, `CausalEdge`, `CausalGraphData` data classes
  - PageRank-based influence calculation algorithm
  - Time series simulation with causal propagation
  - BFS-based propagation path finding

- **Backend Causal Graph API** (`backend/app/api/causal_graph.py`)
  - `GET /api/graph/<graph_id>/causal-graph` - Get causal graph data
  - `POST /api/graph/<graph_id>/causal-graph/rebuild` - Rebuild causal graph
  - `GET /api/graph/<graph_id>/causal-graph/propagation-path` - Get propagation path
  - `GET /api/graph/tasks/<task_id>/causal-graph` - Get causal graph by task ID
  - Support parameters: level_depth, include_agent_groups, time_step

- **Frontend 3D Visualization Component** (`frontend/src/components/CausalGraph3D.vue`)
  - Three.js-based 3D rendering with WebGL
  - **Node rendering**:
    - Sphere geometry with size mapped to influence
    - Color-coded by causal type (agent/event/topic/factor/entity)
    - Glow effect with BackSide material
    - Sprite labels (hidden by default)
    - Click to highlight related nodes and edges
  - **Edge rendering**:
    - Quadratic Bezier curves
    - Thickness mapped to strength
    - Color-coded by type (promote/inhibit/correlate)
    - Arrow indicators for direction
  - **Propagation particle animation**:
    - Particles flowing along edges
    - Speed correlated with edge strength
    - Opacity varies with progress (sine wave)
  - **Layout modes**:
    - Force-directed layout (d3-force-3d)
    - Hierarchical layout (topological sorting)
    - Radial layout (degree-based)
  - **Timeline control**:
    - Play/pause animation
    - Step forward/backward
    - Drag to jump to specific time step
    - Adjustable playback speed (0.5x, 1x, 2x, 4x)
    - Node size changes with activation value
  - **Detail panel**:
    - Node name, type, influence progress bar
    - Current value progress bar
    - Summary and labels display
  - **Legend panel**: Node types and edge types legend
  - **Toolbar**: Layout switch, auto-rotate, reset view, refresh
  - **TWEEN animations**: Smooth transitions for layout changes

- **Frontend Causal Graph View** (`frontend/src/views/CausalGraphView.vue`)
  - Full-page 3D causal graph visualization
  - Header with breadcrumb navigation
  - Status indicator
  - Language switcher integration

- **Frontend API Client** (`frontend/src/api/causalGraph.js`)
  - `getCausalGraph()` - Fetch causal graph data
  - `rebuildCausalGraph()` - Rebuild causal graph
  - `getPropagationPath()` - Get propagation path
  - `getTaskCausalGraph()` - Get causal graph by task ID

- **Internationalization**
  - Chinese translations (`locales/zh.json`)
  - English translations (`locales/en.json`)
  - 30+ translation keys for causal graph UI

- **Dependencies Added**
  - `three` - Three.js 3D rendering library
  - `d3-force-3d` - 3D force-directed graph layout
  - `@tweenjs/tween.js` - Animation tweening library

### Changed

- Updated `backend/app/api/__init__.py` to import causal_graph module
- Updated `frontend/src/router/index.js` to add CausalGraph route

### Technical Details

#### Node Color Mapping
- Agent: #4A90D9 (Blue)
- Event: #E74C3C (Red)
- Topic: #9B59B6 (Purple)
- Factor: #2ECC71 (Green)
- Entity: #F39C12 (Orange)

#### Edge Color Mapping
- Promote: #2ECC71 (Green)
- Inhibit: #E74C3C (Red)
- Correlate: #95A5A6 (Gray)

#### Force Layout Parameters
- Link distance: 80
- Link strength: d.strength * 0.5
- Charge strength: -200
- Collision radius: 15 + d.influence * 10
- Iterations: 100 ticks

#### Time Series Simulation
- Total time steps: 10
- Initial value: influence * 0.3
- Decay factor: 0.9 per step
- Promote effect: source_value * strength * 0.3
- Inhibit effect: -source_value * strength * 0.3
- Correlate effect: source_value * strength * 0.1

#### Three.js Scene Configuration
- Camera: PerspectiveCamera, fov 60, near 0.1, far 5000
- Initial position: (0, 100, 300)
- Renderer: WebGLRenderer, antialias, pixel ratio min(devicePixelRatio, 2)
- Lighting: AmbientLight(0.6) + DirectionalLight(0.8) + PointLight(0.3)
- Fog: Fog(0xfafafa, 500, 2000)
- Ground: GridHelper(500, 50)

### Backward Compatibility

- All existing functionality remains unchanged
- New API endpoints are additive, no breaking changes
- New routes are separate from existing routes
- New components can be optionally used

### Performance Considerations

- Three.js with WebGL for hardware-accelerated rendering
- Efficient particle system with object pooling
- TWEEN.js for smooth animations
- d3-force-3d with configurable iterations
- Responsive design with window resize handling
