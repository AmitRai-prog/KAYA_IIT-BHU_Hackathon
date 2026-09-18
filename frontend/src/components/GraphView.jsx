import React, { useEffect, useRef, useState, useCallback } from 'react';
import cytoscape from 'cytoscape';
import { getGraph } from '../api/apiClient';
import {
  NODE_COLORS,
  NODE_SHAPES,
  EDGE_COLORS,
  SURFACE_COLORS,
  STATUS_COLORS,
  getNodeColor
} from '../theme/tokens';

export default function GraphView({
  onSelectNode,
  selectedNodeId,
  highlightIds = [],
  filterClusterId = null
}) {
  const containerRef = useRef(null);
  const cyRef = useRef(null);
  const minimapCanvasRef = useRef(null);

  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  // Filters State
  const [showMOEdges, setShowMOEdges] = useState(true);
  const [showCrossDomainEdges, setShowCrossDomainEdges] = useState(true);
  const [caseTypeFilter, setCaseTypeFilter] = useState('all'); // 'all' | 'cyber' | 'physical'
  const [visibleNodeTypes, setVisibleNodeTypes] = useState({
    Person: true,
    Case: true,
    Phone: true,
    UPI: true,
    Vehicle: true
  });
  const [showFilterDropdown, setShowFilterDropdown] = useState(false);
  const [showSettingsModal, setShowSettingsModal] = useState(false);
  const [layoutMode, setLayoutMode] = useState('cose');

  const [searchQuery, setSearchQuery] = useState('');
  const [searchResults, setSearchResults] = useState([]);
  const [rawGraphData, setRawGraphData] = useState(null);

  // Fetch graph data from backend
  const loadGraphData = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const params = { limit: 600 };
      if (filterClusterId !== null) params.cluster_id = filterClusterId;
      if (caseTypeFilter !== 'all') params.case_type = caseTypeFilter;
      const data = await getGraph(params);
      setRawGraphData(data);
    } catch (err) {
      console.error('Failed to load graph data:', err);
      setError(err.message || 'Unable to connect to graph database.');
    } finally {
      setLoading(false);
    }
  }, [filterClusterId, caseTypeFilter]);

  useEffect(() => {
    loadGraphData();
  }, [loadGraphData]);

  // Schema-derived Node Type Counts
  const nodeTypeStats = React.useMemo(() => {
    const stats = { Person: 0, Case: 0, Phone: 0, UPI: 0, Vehicle: 0 };
    if (rawGraphData && Array.isArray(rawGraphData.nodes)) {
      rawGraphData.nodes.forEach((n) => {
        const lbl = n.label || 'Default';
        if (stats[lbl] !== undefined) {
          stats[lbl]++;
        }
      });
    }
    return stats;
  }, [rawGraphData]);

  // Transform raw backend graph to Cytoscape elements with active filters
  const buildElements = useCallback((data) => {
    if (!data || !data.nodes) return [];

    const elements = [];
    const validNodeIds = new Set();

    data.nodes.forEach((n) => {
      const typeKey = n.label || 'Default';
      if (visibleNodeTypes[typeKey] === false) return;

      validNodeIds.add(n.id);

      // Dynamic sizing based on Kingpin or Risk score where present
      let nodeSize = 28;
      const score = n.risk_score || n.kingpin_score || null;
      if (score !== null && typeof score === 'number') {
        nodeSize = Math.max(26, Math.min(52, 26 + (score / 100) * 26));
      }

      elements.push({
        data: {
          id: n.id,
          label: n.name || n.id,
          type: n.label,
          typeKey: typeKey,
          risk_score: n.risk_score,
          kingpin_score: n.kingpin_score,
          is_leader: n.is_community_leader,
          city: n.city,
          size: nodeSize,
          color: getNodeColor(typeKey),
          shape: NODE_SHAPES[typeKey] || NODE_SHAPES.Default
        }
      });
    });

    data.links.forEach((l, idx) => {
      const isMO = l.type === 'SIMILAR_MO';
      const isCrossDomain = l.type === 'CROSS_DOMAIN_LINK';

      if (!showMOEdges && isMO) return;
      if (!showCrossDomainEdges && isCrossDomain) return;

      if (validNodeIds.has(l.source) && validNodeIds.has(l.target)) {
        let labelText = l.type;
        if (isMO) {
          labelText = l.similarity_score ? `MO ${(l.similarity_score * 100).toFixed(0)}%` : 'MO';
        } else if (isCrossDomain) {
          const conf = l.confidence || l.similarity_score;
          labelText = conf ? `BRIDGE ${(conf * 100).toFixed(0)}%` : 'BRIDGE';
        }

        elements.push({
          data: {
            id: `edge_${l.source}_${l.target}_${l.type}_${idx}`,
            source: l.source,
            target: l.target,
            type: l.type,
            is_mo: isMO,
            is_cross_domain: isCrossDomain,
            similarity_score: l.similarity_score || l.confidence,
            label: labelText
          }
        });
      }
    });

    return elements;
  }, [showMOEdges, showCrossDomainEdges, visibleNodeTypes]);

  // Mini-map rendering callback
  const updateMinimap = useCallback(() => {
    const cy = cyRef.current;
    const canvas = minimapCanvasRef.current;
    if (!cy || !canvas) return;

    const ctx = canvas.getContext('2d');
    if (!ctx) return;

    const width = canvas.width;
    const height = canvas.height;
    ctx.clearRect(0, 0, width, height);

    const bb = cy.elements().boundingBox();
    if (!bb || bb.w === 0 || bb.h === 0) return;

    const padding = 10;
    const scaleX = (width - padding * 2) / bb.w;
    const scaleY = (height - padding * 2) / bb.h;
    const scale = Math.min(scaleX, scaleY);

    const offsetX = padding + (width - padding * 2 - bb.w * scale) / 2;
    const offsetY = padding + (height - padding * 2 - bb.h * scale) / 2;

    // Draw all nodes on minimap
    cy.nodes().forEach((node) => {
      const pos = node.position();
      const x = (pos.x - bb.x1) * scale + offsetX;
      const y = (pos.y - bb.y1) * scale + offsetY;
      const type = node.data('type');

      ctx.fillStyle = getNodeColor(type);
      ctx.beginPath();
      ctx.arc(x, y, 2.5, 0, Math.PI * 2);
      ctx.fill();
    });

    // Draw camera viewport bounds
    const extent = cy.extent();
    const vpX1 = (extent.x1 - bb.x1) * scale + offsetX;
    const vpY1 = (extent.y1 - bb.y1) * scale + offsetY;
    const vpW = (extent.x2 - extent.x1) * scale;
    const vpH = (extent.y2 - extent.y1) * scale;

    ctx.strokeStyle = EDGE_COLORS.highlight;
    ctx.lineWidth = 1.5;
    ctx.strokeRect(vpX1, vpY1, vpW, vpH);
    ctx.fillStyle = 'rgba(2, 132, 199, 0.08)';
    ctx.fillRect(vpX1, vpY1, vpW, vpH);
  }, []);

  // Initialize and update Cytoscape instance
  useEffect(() => {
    if (!containerRef.current || !rawGraphData) return;

    const elements = buildElements(rawGraphData);

    if (cyRef.current) {
      cyRef.current.destroy();
    }

    const cy = cytoscape({
      container: containerRef.current,
      elements: elements,
      boxSelectionEnabled: false,
      autounselectify: false,
      wheelSensitivity: 0.25,
      style: [
        {
          selector: 'node',
          style: {
            'background-color': 'data(color)',
            'shape': 'data(shape)',
            'width': 'data(size)',
            'height': 'data(size)',
            'label': 'data(label)',
            'color': SURFACE_COLORS.textPrimary,
            'font-size': '10px',
            'font-family': 'sans-serif',
            'text-valign': 'bottom',
            'text-margin-y': 4,
            'text-wrap': 'ellipsis',
            'text-max-width': '85px',
            'border-width': 1.5,
            'border-color': SURFACE_COLORS.borderHighlight,
            'transition-property': 'background-color, border-color, width, height, opacity',
            'transition-duration': '0.2s'
          }
        },
        {
          selector: 'node[is_leader = true]',
          style: {
            'border-width': 3,
            'border-color': '#f59e0b',
            'border-opacity': 0.9
          }
        },
        {
          selector: 'node:selected',
          style: {
            'border-width': 3.5,
            'border-color': SURFACE_COLORS.activeNavBg,
            'border-opacity': 1.0,
            'shadow-blur': 10,
            'shadow-color': 'rgba(15, 23, 42, 0.35)',
            'shadow-opacity': 0.6
          }
        },
        {
          selector: 'edge',
          style: {
            'width': 1.5,
            'line-color': EDGE_COLORS.direct,
            'target-arrow-color': EDGE_COLORS.direct,
            'target-arrow-shape': 'triangle',
            'curve-style': 'bezier',
            'font-size': '8px',
            'color': SURFACE_COLORS.textSecondary,
            'text-rotation': 'autorotate',
            'text-margin-y': -6
          }
        },
        {
          selector: 'edge[is_mo = true]',
          style: {
            'line-style': 'dashed',
            'line-dash-pattern': [6, 3],
            'line-color': EDGE_COLORS.mo,
            'width': 2.0,
            'target-arrow-shape': 'none',
            'color': EDGE_COLORS.mo,
            'font-size': '8px',
            'font-weight': 'bold',
            'label': 'data(label)'
          }
        },
        {
          selector: 'edge[is_cross_domain = true]',
          style: {
            'line-style': 'dashed',
            'line-dash-pattern': [3, 3],
            'line-color': EDGE_COLORS.crossDomain,
            'width': 2.5,
            'target-arrow-shape': 'none',
            'color': EDGE_COLORS.crossDomain,
            'font-size': '8px',
            'font-weight': 'bold',
            'label': 'data(label)'
          }
        },
        {
          selector: 'edge.highlighted',
          style: {
            'width': 3,
            'line-color': EDGE_COLORS.highlight,
            'target-arrow-color': EDGE_COLORS.highlight,
            'opacity': 1
          }
        },
        {
          selector: '.dimmed',
          style: {
            'opacity': 0.15
          }
        },
        {
          selector: '.highlighted-node',
          style: {
            'border-width': 3.5,
            'border-color': EDGE_COLORS.highlight,
            'shadow-blur': 14,
            'shadow-color': 'rgba(2, 132, 199, 0.4)',
            'shadow-opacity': 0.8
          }
        }
      ],
      layout: {
        name: layoutMode,
        animate: false,
        randomize: false,
        idealEdgeLength: 100,
        nodeOverlap: 20,
        refresh: 20,
        fit: true,
        padding: 40,
        componentSpacing: 100,
        nodeRepulsion: 400000,
        edgeElasticity: 100,
        nestingFactor: 5,
        gravity: 80,
        numIter: 400,
        initialTemp: 200,
        coolingFactor: 0.95,
        minTemp: 1.0
      }
    });

    // Wire Node Click Handler
    cy.on('tap', 'node', (evt) => {
      const node = evt.target;
      const nodeId = node.data('id');
      const nodeType = node.data('type');
      if (onSelectNode) {
        onSelectNode(nodeId, nodeType);
      }
    });

    // Deselect click
    cy.on('tap', (evt) => {
      if (evt.target === cy) {
        cy.elements().removeClass('dimmed highlighted highlighted-node');
      }
    });

    // Minimap sync listeners
    cy.on('pan zoom render', updateMinimap);

    cyRef.current = cy;
    setTimeout(() => {
      updateMinimap();
    }, 100);

    return () => {
      if (cyRef.current) {
        cyRef.current.destroy();
      }
    };
  }, [rawGraphData, buildElements, onSelectNode, layoutMode, updateMinimap]);

  // Synchronize highlights when props change
  useEffect(() => {
    const cy = cyRef.current;
    if (!cy) return;

    cy.elements().removeClass('highlighted highlighted-node dimmed');

    const idsToHighlight = new Set(highlightIds);
    if (selectedNodeId) idsToHighlight.add(selectedNodeId);

    if (idsToHighlight.size === 0) return;

    cy.elements().addClass('dimmed');

    idsToHighlight.forEach((id) => {
      const node = cy.getElementById(id);
      if (node && node.length > 0) {
        node.removeClass('dimmed').addClass('highlighted-node');
        node.connectedEdges().removeClass('dimmed').addClass('highlighted');
        node.neighborhood('node').removeClass('dimmed');
      }
    });

    // Center on primary selection
    if (selectedNodeId) {
      const selected = cy.getElementById(selectedNodeId);
      if (selected && selected.length > 0) {
        selected.select();
        cy.animate({
          center: { eles: selected },
          zoom: Math.max(cy.zoom(), 1.0),
          duration: 350
        });
      }
    }
    updateMinimap();
  }, [selectedNodeId, highlightIds, updateMinimap]);

  // Toolbar Handlers
  const handleZoomIn = () => {
    if (cyRef.current) {
      cyRef.current.zoom(cyRef.current.zoom() * 1.25);
      updateMinimap();
    }
  };

  const handleZoomOut = () => {
    if (cyRef.current) {
      cyRef.current.zoom(cyRef.current.zoom() * 0.8);
      updateMinimap();
    }
  };

  const handleFit = () => {
    if (cyRef.current) {
      cyRef.current.fit(undefined, 40);
      updateMinimap();
    }
  };

  const handleReset = () => {
    if (cyRef.current) {
      cyRef.current.reset();
      cyRef.current.fit(undefined, 40);
      cyRef.current.elements().removeClass('dimmed highlighted highlighted-node');
      updateMinimap();
    }
  };

  // Local Search Input Handler
  const handleSearchChange = (e) => {
    const q = e.target.value;
    setSearchQuery(q);
    if (!q.trim() || !rawGraphData) {
      setSearchResults([]);
      return;
    }
    const clean = q.toLowerCase().trim();
    const matches = (rawGraphData.nodes || [])
      .filter((n) => (n.name && n.name.toLowerCase().includes(clean)) || (n.id && n.id.toLowerCase().includes(clean)))
      .slice(0, 8);
    setSearchResults(matches);
  };

  const selectSearchResult = (item) => {
    setSearchQuery(item.name || item.id);
    setSearchResults([]);
    if (onSelectNode) {
      onSelectNode(item.id, item.label);
    }
  };

  return (
    <div
      style={{
        position: 'relative',
        width: '100%',
        height: '100%',
        overflow: 'hidden',
        background: SURFACE_COLORS.appBg
      }}
      id="graph-view-container"
    >
      {/* Loading Overlay */}
      {loading && (
        <div
          style={{
            position: 'absolute',
            inset: 0,
            background: 'rgba(255, 255, 255, 0.8)',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            zIndex: 30,
            backdropFilter: 'blur(2px)'
          }}
        >
          <div style={{ textAlign: 'center' }}>
            <div className="status-dot online" style={{ width: '12px', height: '12px', margin: '0 auto 8px' }} />
            <div style={{ fontSize: '0.85rem', color: SURFACE_COLORS.textPrimary, fontWeight: 600 }}>
              Rendering Criminal Network Graph...
            </div>
            <div style={{ fontSize: '0.74rem', color: SURFACE_COLORS.textSecondary }}>
              Computing graph centralities and edge linkages
            </div>
          </div>
        </div>
      )}

      {/* Error Callout */}
      {error && (
        <div style={{ position: 'absolute', top: '16px', left: '16px', zIndex: 40, maxWidth: '380px' }}>
          <div className="error-callout">
            <div style={{ fontWeight: 600 }}>Graph Visualizer Error</div>
            <div>{error}</div>
            <button className="btn-primary" onClick={loadGraphData} style={{ marginTop: '6px' }}>
              Retry Connection
            </button>
          </div>
        </div>
      )}

      {/* Cytoscape Canvas */}
      <div
        ref={containerRef}
        id="cytoscape-canvas"
        style={{ width: '100%', height: '100%', outline: 'none' }}
      />

      {/* Top Left Floating Toolbar: Search & Dynamic Schema Legend */}
      <div
        style={{
          position: 'absolute',
          top: '14px',
          left: '14px',
          zIndex: 10,
          display: 'flex',
          flexDirection: 'column',
          gap: '8px',
          width: '280px'
        }}
      >
        {/* Local Search Autocomplete */}
        <div style={{ position: 'relative' }}>
          <input
            id="graph-search-input"
            type="text"
            className="search-input"
            placeholder="Search loaded canvas nodes..."
            value={searchQuery}
            onChange={handleSearchChange}
          />
          {searchResults.length > 0 && (
            <div
              style={{
                position: 'absolute',
                top: '100%',
                left: 0,
                right: 0,
                marginTop: '4px',
                background: '#ffffff',
                border: `1px solid ${SURFACE_COLORS.border}`,
                borderRadius: 'var(--radius-sm)',
                boxShadow: 'var(--shadow-elevated)',
                zIndex: 25,
                overflow: 'hidden'
              }}
            >
              {searchResults.map((r) => (
                <div
                  key={r.id}
                  onClick={() => selectSearchResult(r)}
                  style={{
                    padding: '7px 10px',
                    fontSize: '0.78rem',
                    cursor: 'pointer',
                    display: 'flex',
                    justifyContent: 'space-between',
                    alignItems: 'center',
                    borderBottom: `1px solid ${SURFACE_COLORS.borderSubtle}`
                  }}
                  onMouseEnter={(e) => (e.currentTarget.style.background = SURFACE_COLORS.appBg)}
                  onMouseLeave={(e) => (e.currentTarget.style.background = '#ffffff')}
                >
                  <span style={{ fontWeight: 600, color: SURFACE_COLORS.textPrimary }}>{r.name || r.id}</span>
                  <span
                    style={{
                      fontSize: '0.68rem',
                      padding: '2px 6px',
                      borderRadius: '4px',
                      background: SURFACE_COLORS.borderSubtle,
                      color: getNodeColor(r.label)
                    }}
                  >
                    {r.label}
                  </span>
                </div>
              ))}
            </div>
          )}
        </div>

        {/* Schema-Derived Node-Type Legend */}
        <div
          id="graph-node-legend"
          style={{
            display: 'flex',
            flexWrap: 'wrap',
            gap: '6px',
            padding: '7px 10px',
            background: '#ffffff',
            borderRadius: 'var(--radius-sm)',
            border: `1px solid ${SURFACE_COLORS.border}`,
            boxShadow: 'var(--shadow-sm)',
            fontSize: '0.72rem'
          }}
        >
          {Object.entries(nodeTypeStats).map(([type, count]) => (
            <div key={type} style={{ display: 'flex', alignItems: 'center', gap: '4px' }}>
              <span style={{ color: getNodeColor(type), fontSize: '0.85rem' }}>●</span>
              <span style={{ color: SURFACE_COLORS.textPrimary, fontWeight: 500 }}>{type}</span>
              <span style={{ color: SURFACE_COLORS.textMuted, fontSize: '0.68rem' }}>({count})</span>
            </div>
          ))}
        </div>

        {/* Edge Legend showing THREE distinct styles */}
        <div
          id="graph-edge-legend"
          style={{
            display: 'flex',
            flexDirection: 'column',
            gap: '4px',
            padding: '7px 10px',
            background: '#ffffff',
            borderRadius: 'var(--radius-sm)',
            border: `1px solid ${SURFACE_COLORS.border}`,
            boxShadow: 'var(--shadow-sm)',
            fontSize: '0.7rem'
          }}
        >
          <div style={{ fontSize: '0.68rem', fontWeight: 700, color: SURFACE_COLORS.textSecondary, textTransform: 'uppercase' }}>
            Relationship Styles
          </div>
          <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
            <span style={{ display: 'inline-block', width: '20px', height: '2px', background: EDGE_COLORS.direct }} />
            <span style={{ color: SURFACE_COLORS.textPrimary }}>Direct Relationship (Solid)</span>
          </div>
          <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
            <span style={{ display: 'inline-block', width: '20px', borderTop: `2px dashed ${EDGE_COLORS.mo}` }} />
            <span style={{ color: SURFACE_COLORS.textPrimary }}>MO Similarity (Dashed)</span>
          </div>
          <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
            <span style={{ display: 'inline-block', width: '20px', borderTop: `2.5px dashed ${EDGE_COLORS.crossDomain}` }} />
            <span style={{ color: EDGE_COLORS.crossDomain, fontWeight: 600 }}>Cross-Domain Link (Bridge)</span>
          </div>
        </div>
      </div>

      {/* Bottom Left Floating Graph Controls Toolbar */}
      <div
        style={{
          position: 'absolute',
          bottom: '16px',
          left: '14px',
          zIndex: 10,
          display: 'flex',
          alignItems: 'center',
          gap: '6px',
          background: '#ffffff',
          padding: '6px 8px',
          borderRadius: 'var(--radius-sm)',
          border: `1px solid ${SURFACE_COLORS.border}`,
          boxShadow: 'var(--shadow-sm)'
        }}
      >
        <button id="btn-zoom-in" className="btn-secondary" onClick={handleZoomIn} title="Zoom In" style={{ padding: '4px 10px' }}>
          +
        </button>
        <button id="btn-zoom-out" className="btn-secondary" onClick={handleZoomOut} title="Zoom Out" style={{ padding: '4px 10px' }}>
          -
        </button>
        <button id="btn-fit" className="btn-secondary" onClick={handleFit} title="Fit View" style={{ padding: '4px 10px' }}>
          Fit View
        </button>
        <button id="btn-reset" className="btn-secondary" onClick={handleReset} title="Reset View" style={{ padding: '4px 10px' }}>
          Reset
        </button>

        {/* Filters Toggle Button */}
        <div style={{ position: 'relative' }}>
          <button
            id="btn-graph-filters"
            className="btn-secondary"
            onClick={() => setShowFilterDropdown((prev) => !prev)}
            style={{ padding: '4px 10px', display: 'flex', alignItems: 'center', gap: '4px' }}
          >
            <span>⚙️ Filters</span>
          </button>

          {showFilterDropdown && (
            <div
              id="graph-filters-dropdown"
              style={{
                position: 'absolute',
                bottom: '100%',
                left: 0,
                marginBottom: '8px',
                width: '240px',
                background: '#ffffff',
                border: `1px solid ${SURFACE_COLORS.border}`,
                borderRadius: 'var(--radius-md)',
                boxShadow: 'var(--shadow-elevated)',
                padding: '12px',
                zIndex: 25,
                fontSize: '0.78rem'
              }}
            >
              <div style={{ fontWeight: 700, marginBottom: '8px', color: SURFACE_COLORS.textPrimary }}>
                Filter Canvas Elements
              </div>

              {/* Case Type Radio */}
              <div style={{ marginBottom: '10px' }}>
                <div style={{ fontSize: '0.72rem', color: SURFACE_COLORS.textSecondary, marginBottom: '4px' }}>
                  Case Type:
                </div>
                <div style={{ display: 'flex', gap: '6px' }}>
                  {['all', 'cyber', 'physical'].map((ct) => (
                    <button
                      key={ct}
                      onClick={() => setCaseTypeFilter(ct)}
                      className={caseTypeFilter === ct ? 'btn-primary' : 'btn-secondary'}
                      style={{ padding: '2px 8px', fontSize: '0.72rem', textTransform: 'capitalize' }}
                    >
                      {ct}
                    </button>
                  ))}
                </div>
              </div>

              {/* Edge Toggles */}
              <div style={{ display: 'flex', flexDirection: 'column', gap: '6px', marginBottom: '10px' }}>
                <label style={{ display: 'flex', alignItems: 'center', gap: '6px', cursor: 'pointer' }}>
                  <input
                    type="checkbox"
                    checked={showMOEdges}
                    onChange={(e) => setShowMOEdges(e.target.checked)}
                  />
                  <span>Show SIMILAR_MO Edges</span>
                </label>
                <label style={{ display: 'flex', alignItems: 'center', gap: '6px', cursor: 'pointer' }}>
                  <input
                    type="checkbox"
                    checked={showCrossDomainEdges}
                    onChange={(e) => setShowCrossDomainEdges(e.target.checked)}
                  />
                  <span>Show CROSS_DOMAIN_LINK Edges</span>
                </label>
              </div>

              {/* Node Types Toggles */}
              <div style={{ borderTop: `1px solid ${SURFACE_COLORS.border}`, paddingTop: '8px' }}>
                <div style={{ fontSize: '0.72rem', color: SURFACE_COLORS.textSecondary, marginBottom: '4px' }}>
                  Visible Node Types:
                </div>
                <div style={{ display: 'flex', flexDirection: 'column', gap: '4px' }}>
                  {Object.keys(visibleNodeTypes).map((nt) => (
                    <label key={nt} style={{ display: 'flex', alignItems: 'center', gap: '6px', cursor: 'pointer' }}>
                      <input
                        type="checkbox"
                        checked={visibleNodeTypes[nt]}
                        onChange={(e) => setVisibleNodeTypes((prev) => ({ ...prev, [nt]: e.target.checked }))}
                      />
                      <span style={{ color: getNodeColor(nt), fontWeight: 500 }}>● {nt}</span>
                    </label>
                  ))}
                </div>
              </div>
            </div>
          )}
        </div>

        {/* Settings Toggle */}
        <button
          id="btn-graph-settings"
          className="btn-secondary"
          onClick={() => setShowSettingsModal((prev) => !prev)}
          title="Graph Settings"
          style={{ padding: '4px 8px' }}
        >
          🔧
        </button>

        {showSettingsModal && (
          <div
            id="graph-settings-dropdown"
            style={{
              position: 'absolute',
              bottom: '100%',
              left: '120px',
              marginBottom: '8px',
              width: '200px',
              background: '#ffffff',
              border: `1px solid ${SURFACE_COLORS.border}`,
              borderRadius: 'var(--radius-md)',
              boxShadow: 'var(--shadow-elevated)',
              padding: '12px',
              zIndex: 25,
              fontSize: '0.78rem'
            }}
          >
            <div style={{ fontWeight: 700, marginBottom: '8px', color: SURFACE_COLORS.textPrimary }}>
              Layout Engine
            </div>
            <div style={{ display: 'flex', flexDirection: 'column', gap: '6px' }}>
              {['cose', 'concentric', 'breadthfirst', 'circle'].map((mode) => (
                <button
                  key={mode}
                  onClick={() => {
                    setLayoutMode(mode);
                    setShowSettingsModal(false);
                  }}
                  className={layoutMode === mode ? 'btn-primary' : 'btn-secondary'}
                  style={{ padding: '3px 8px', fontSize: '0.72rem', textTransform: 'capitalize', justifyContent: 'flex-start' }}
                >
                  {mode} layout
                </button>
              ))}
            </div>
          </div>
        )}
      </div>

      {/* Bottom Right Floating Mini-Map Viewport Thumbnail */}
      <div
        id="graph-minimap-container"
        style={{
          position: 'absolute',
          bottom: '16px',
          right: '16px',
          zIndex: 10,
          background: '#ffffff',
          borderRadius: 'var(--radius-sm)',
          border: `1px solid ${SURFACE_COLORS.border}`,
          boxShadow: 'var(--shadow-card)',
          padding: '4px',
          display: 'flex',
          flexDirection: 'column',
          alignItems: 'center'
        }}
      >
        <div style={{ fontSize: '0.64rem', color: SURFACE_COLORS.textMuted, marginBottom: '2px', fontWeight: 600 }}>
          MINI-MAP
        </div>
        <canvas
          ref={minimapCanvasRef}
          id="minimap-canvas"
          width="130"
          height="85"
          style={{
            background: SURFACE_COLORS.appBg,
            borderRadius: '4px',
            border: `1px solid ${SURFACE_COLORS.borderSubtle}`
          }}
        />
      </div>
    </div>
  );
}
