import React, { useState, useEffect, useCallback, useRef } from 'react';
import {
  getHealth,
  getGraph,
  getKingpinScores,
  getLeads,
  getCases,
  searchEntities,
  getWatchlist
} from './api/apiClient';
import GraphView from './components/GraphView';
import InspectorView from './components/InspectorView';
import LeadCard from './components/LeadCard';
import TimelineView from './components/TimelineView';
import AgentChat from './components/AgentChat';
import HeatMapView from './components/HeatMapView';
import BottomWidgetRow from './components/BottomWidgetRow';
import {
  SURFACE_COLORS,
  STATUS_COLORS,
  RISK_SCALE,
  NODE_COLORS,
  SUB_SCORE_COLORS,
  getRiskLevel,
  getSeverityLevel,
  getNodeColor,
  getNodeIcon
} from './theme/tokens';

export default function App() {
  // Navigation: Left Sidebar
  const [activeNav, setActiveNav] = useState('graph'); // 'home' | 'investigation' | 'graph' | 'cases' | 'entities' | 'reports'

  // Right Side Panel Active Tab
  const [activeTab, setActiveTab] = useState('inspector'); // 'inspector' | 'leads' | 'timeline' | 'agent' | 'map'

  // Selected Node / Case / Highlighting State
  const [selectedNodeId, setSelectedNodeId] = useState('PER_001_VIKRAM');
  const [selectedNodeType, setSelectedNodeType] = useState('Person');
  const [selectedCaseId, setSelectedCaseId] = useState('FIR-2024-VNS-0012');
  const [highlightIds, setHighlightIds] = useState(['PER_001_VIKRAM']);
  const [selectedLeadCluster, setSelectedLeadCluster] = useState(null);

  // System Health State (Polled every 15s)
  const [apiStatus, setApiStatus] = useState('checking'); // 'online' | 'offline' | 'checking'
  const [dbStatus, setDbStatus] = useState('connecting');

  // Leads State
  const [leads, setLeads] = useState([]);

  // Cases List for Directory View
  const [casesList, setCasesList] = useState([]);
  const [casesLoading, setCasesLoading] = useState(false);

  // Watchlist & Entities for Entities View
  const [watchlist, setWatchlist] = useState([]);
  const [topEntities, setTopEntities] = useState([]);

  // Global Search Autocomplete State
  const [searchQuery, setSearchQuery] = useState('');
  const [searchResults, setSearchResults] = useState([]);
  const [searchLoading, setSearchLoading] = useState(false);
  const [searchOpen, setSearchOpen] = useState(false);
  const searchRef = useRef(null);
  const searchDebounceRef = useRef(null);

  // 1. Health Poll (Every 15s)
  const checkHealth = useCallback(async () => {
    try {
      const res = await getHealth();
      if (res && res.status === 'healthy') {
        setApiStatus('online');
        setDbStatus(res.database || 'connected');
      } else {
        setApiStatus('offline');
        setDbStatus(res.database || 'degraded');
      }
    } catch {
      setApiStatus('offline');
      setDbStatus('unreachable');
    }
  }, []);

  useEffect(() => {
    checkHealth();
    const interval = setInterval(checkHealth, 15000);
    return () => clearInterval(interval);
  }, [checkHealth]);

  // 2. Fetch Initial Leads & Directory Data
  useEffect(() => {
    getLeads()
      .then((data) => setLeads(Array.isArray(data) ? data : []))
      .catch((err) => console.error('Failed to fetch leads:', err));

    getCases()
      .then((data) => setCasesList(Array.isArray(data) ? data : []))
      .catch((err) => console.error('Failed to fetch cases list:', err));

    getKingpinScores(25)
      .then((data) => setTopEntities(Array.isArray(data) ? data : []))
      .catch((err) => console.error('Failed to fetch top entities:', err));

    getWatchlist()
      .then((data) => setWatchlist(Array.isArray(data) ? data : []))
      .catch((err) => console.error('Failed to fetch watchlist:', err));
  }, []);

  // 3. Global Search Input Change with Debounce (Canonical Entity Resolution)
  const handleSearchChange = (e) => {
    const val = e.target.value;
    setSearchQuery(val);

    if (searchDebounceRef.current) {
      clearTimeout(searchDebounceRef.current);
    }

    if (!val || val.trim().length === 0) {
      setSearchResults([]);
      setSearchOpen(false);
      return;
    }

    searchDebounceRef.current = setTimeout(async () => {
      setSearchLoading(true);
      try {
        const res = await searchEntities(val.trim());
        setSearchResults(res?.results || []);
        setSearchOpen(true);
      } catch (err) {
        console.error('Search error:', err);
        setSearchResults([]);
      } finally {
        setSearchLoading(false);
      }
    }, 250);
  };

  // Close search dropdown on click outside
  useEffect(() => {
    const handleClickOutside = (e) => {
      if (searchRef.current && !searchRef.current.contains(e.target)) {
        setSearchOpen(false);
      }
    };
    document.addEventListener('mousedown', handleClickOutside);
    return () => document.removeEventListener('mousedown', handleClickOutside);
  }, []);

  // Select result from search
  const handleSelectSearchResult = (item) => {
    const id = item.id;
    const type = item.label || (id.startsWith('PER_') ? 'Person' : id.startsWith('FIR-') || id.startsWith('CYBER-') ? 'Case' : 'Entity');

    setSelectedNodeId(id);
    setSelectedNodeType(type);
    setHighlightIds([id]);

    if (type === 'Case' || id.startsWith('FIR-') || id.startsWith('CYBER-')) {
      setSelectedCaseId(id);
    }

    setActiveNav('graph');
    setActiveTab('inspector');
    setSearchOpen(false);
    setSearchQuery(item.name || id);
  };

  // Select node from GraphView or Bottom Widgets
  const handleSelectNode = (nodeId, nodeType) => {
    setSelectedNodeId(nodeId);
    setSelectedNodeType(nodeType);
    if (nodeType === 'Case' || nodeId.startsWith('FIR-') || nodeId.startsWith('CYBER-')) {
      setSelectedCaseId(nodeId);
    }
    setHighlightIds([nodeId]);
    setActiveTab('inspector');
  };

  // Select lead
  const handleSelectLead = (clusterId, caseIds) => {
    setSelectedLeadCluster(clusterId);
    setHighlightIds(caseIds || []);
    if (caseIds && caseIds.length > 0) {
      setSelectedCaseId(caseIds[0]);
    }
  };

  // Select case from list or map
  const handleSelectCase = (caseId) => {
    setSelectedCaseId(caseId);
    setSelectedNodeId(caseId);
    setSelectedNodeType('Case');
    setHighlightIds([caseId]);
    setActiveNav('graph');
    setActiveTab('inspector');
  };

  // View timeline from inspector
  const handleViewTimeline = (caseId) => {
    if (caseId) {
      setSelectedCaseId(caseId);
      setActiveTab('timeline');
    }
  };

  // Handle citation click from AI Agent
  const handleSelectCitation = (citationId, shouldSwitchTab = false) => {
    if (!citationId) return false;
    setSelectedNodeId(citationId);
    setHighlightIds([citationId]);

    const isCase = citationId.startsWith('FIR-') || citationId.startsWith('CYBER-');
    if (isCase) {
      setSelectedNodeType('Case');
      setSelectedCaseId(citationId);
    } else {
      setSelectedNodeType('Person');
    }

    setActiveNav('graph');
    if (shouldSwitchTab) {
      setActiveTab('inspector');
    }
    return true;
  };

  return (
    <div className="dashboard-layout" id="app-root">
      {/* ============================================================= */}
      {/* 1. TOP NAVBAR                                                 */}
      {/* ============================================================= */}
      <header className="top-navbar" id="top-navbar">
        {/* Left: Branding & Title */}
        <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
          <div
            style={{
              width: '32px',
              height: '32px',
              borderRadius: '6px',
              backgroundColor: SURFACE_COLORS.activeNavBg,
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
              fontWeight: 900,
              color: '#ffffff',
              fontSize: '0.9rem'
            }}
          >
            S
          </div>
          <div>
            <div style={{ fontSize: '0.92rem', fontWeight: 800, letterSpacing: '0.02em', color: SURFACE_COLORS.textPrimary }}>
              SHERLOCK AI <span style={{ color: STATUS_COLORS.confidenceBar, fontWeight: 500 }}>// CRIMINAL INTELLIGENCE</span>
            </div>
            <div style={{ fontSize: '0.68rem', color: SURFACE_COLORS.textSecondary }}>
              Multi-Jurisdictional Cross-Domain Network Platform
            </div>
          </div>
        </div>

        {/* Center: Global Search Input with Autocomplete */}
        <div ref={searchRef} style={{ position: 'relative', width: '380px' }}>
          <div
            style={{
              display: 'flex',
              alignItems: 'center',
              backgroundColor: SURFACE_COLORS.appBg,
              border: `1px solid ${SURFACE_COLORS.border}`,
              borderRadius: 'var(--radius-md)',
              padding: '6px 12px',
              gap: '8px'
            }}
          >
            <span style={{ color: SURFACE_COLORS.textMuted, fontSize: '0.85rem' }}>🔍</span>
            <input
              id="global-search-input"
              type="text"
              placeholder="Search entities, aliases, cases... (e.g. Vicky, Vikram)"
              value={searchQuery}
              onChange={handleSearchChange}
              onFocus={() => {
                if (searchResults.length > 0) setSearchOpen(true);
              }}
              style={{
                border: 'none',
                background: 'transparent',
                outline: 'none',
                width: '100%',
                fontSize: '0.78rem',
                color: SURFACE_COLORS.textPrimary
              }}
            />
            {searchLoading && (
              <span style={{ fontSize: '0.7rem', color: SURFACE_COLORS.textMuted }}>...</span>
            )}
            {searchQuery && (
              <button
                onClick={() => {
                  setSearchQuery('');
                  setSearchResults([]);
                  setSearchOpen(false);
                }}
                style={{
                  border: 'none',
                  background: 'transparent',
                  color: SURFACE_COLORS.textMuted,
                  cursor: 'pointer',
                  fontSize: '0.75rem'
                }}
              >
                ✕
              </button>
            )}
          </div>

          {/* Autocomplete Dropdown */}
          {searchOpen && (
            <div
              id="search-dropdown"
              style={{
                position: 'absolute',
                top: '100%',
                left: 0,
                right: 0,
                marginTop: '4px',
                backgroundColor: SURFACE_COLORS.cardBg,
                border: `1px solid ${SURFACE_COLORS.border}`,
                borderRadius: 'var(--radius-md)',
                boxShadow: SURFACE_COLORS.shadowElevated,
                maxHeight: '320px',
                overflowY: 'auto',
                zIndex: 100,
                padding: '4px 0'
              }}
            >
              {searchResults.length === 0 ? (
                <div style={{ padding: '12px', textAlign: 'center', fontSize: '0.76rem', color: SURFACE_COLORS.textMuted }}>
                  No matching entities or cases found for &quot;{searchQuery}&quot;
                </div>
              ) : (
                searchResults.map((item, idx) => {
                  const icon = getNodeIcon(item.label || 'Person');
                  const col = getNodeColor(item.label || 'Person');
                  const risk = item.risk_score ? getRiskLevel(item.risk_score) : null;
                  return (
                    <div
                      key={item.id || idx}
                      onClick={() => handleSelectSearchResult(item)}
                      style={{
                        display: 'flex',
                        alignItems: 'center',
                        justifyContent: 'space-between',
                        padding: '8px 12px',
                        cursor: 'pointer',
                        borderBottom: `1px solid ${SURFACE_COLORS.borderSubtle}`,
                        transition: 'background 0.15s ease'
                      }}
                      onMouseEnter={(e) => (e.currentTarget.style.backgroundColor = SURFACE_COLORS.appBg)}
                      onMouseLeave={(e) => (e.currentTarget.style.backgroundColor = 'transparent')}
                    >
                      <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                        <span
                          style={{
                            width: '24px',
                            height: '24px',
                            borderRadius: '4px',
                            backgroundColor: col,
                            display: 'flex',
                            alignItems: 'center',
                            justifyContent: 'center',
                            color: '#ffffff',
                            fontSize: '0.75rem'
                          }}
                        >
                          {icon}
                        </span>
                        <div>
                          <div style={{ fontSize: '0.78rem', fontWeight: 700, color: SURFACE_COLORS.textPrimary }}>
                            {item.name}
                          </div>
                          <div style={{ fontSize: '0.68rem', color: SURFACE_COLORS.textMuted, fontFamily: 'var(--font-mono)' }}>
                            {item.id} {item.city ? `• ${item.city}` : ''}
                          </div>
                        </div>
                      </div>

                      <div style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
                        <span className="badge badge-blue" style={{ fontSize: '0.64rem' }}>
                          {item.label}
                        </span>
                        {risk && (
                          <span
                            className="badge"
                            style={{
                              backgroundColor: risk.bg,
                              color: risk.color,
                              borderColor: risk.border,
                              fontSize: '0.64rem',
                              fontWeight: 700
                            }}
                          >
                            {Math.round(risk.numeric * 10) / 10}
                          </span>
                        )}
                      </div>
                    </div>
                  );
                })
              )}
            </div>
          )}
        </div>

        {/* Right: Actions & User Avatar */}
        <div style={{ display: 'flex', alignItems: 'center', gap: '14px' }}>
          {/* Notification Bell (Static icon, no live feed) */}
          <div
            title="System Notifications"
            style={{
              width: '32px',
              height: '32px',
              borderRadius: 'var(--radius-sm)',
              border: `1px solid ${SURFACE_COLORS.border}`,
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
              cursor: 'pointer',
              fontSize: '0.9rem',
              color: SURFACE_COLORS.textSecondary,
              position: 'relative'
            }}
          >
            🔔
            <span
              style={{
                position: 'absolute',
                top: '5px',
                right: '5px',
                width: '6px',
                height: '6px',
                borderRadius: '50%',
                backgroundColor: STATUS_COLORS.confidenceBar
              }}
            />
          </div>

          {/* User Profile */}
          <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
            <div
              style={{
                width: '32px',
                height: '32px',
                borderRadius: '50%',
                backgroundColor: SURFACE_COLORS.activeNavBg,
                color: '#ffffff',
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
                fontWeight: 700,
                fontSize: '0.78rem'
              }}
            >
              IO
            </div>
            <div style={{ display: 'flex', flexDirection: 'column' }}>
              <span style={{ fontSize: '0.78rem', fontWeight: 700, color: SURFACE_COLORS.textPrimary }}>
                Inv. Officer
              </span>
              <span style={{ fontSize: '0.64rem', color: SURFACE_COLORS.textSecondary }}>
                Special Crime Cell
              </span>
            </div>
          </div>
        </div>
      </header>

      {/* ============================================================= */}
      {/* 2. APP BODY (Sidebar + Main Content)                          */}
      {/* ============================================================= */}
      <div className="app-body-container" id="app-body-container">
        {/* Left Sidebar Navigation */}
        <aside className="sidebar-nav" id="sidebar-nav">
          <nav className="sidebar-menu">
            <button
              id="nav-btn-home"
              className={`sidebar-nav-item ${activeNav === 'home' ? 'active' : ''}`}
              onClick={() => setActiveNav('home')}
            >
              <span>🏠</span>
              <span>Home</span>
            </button>
            <button
              id="nav-btn-investigation"
              className={`sidebar-nav-item ${activeNav === 'investigation' ? 'active' : ''}`}
              onClick={() => setActiveNav('investigation')}
            >
              <span>🎯</span>
              <span>Investigation</span>
            </button>
            <button
              id="nav-btn-graph"
              className={`sidebar-nav-item ${activeNav === 'graph' ? 'active' : ''}`}
              onClick={() => setActiveNav('graph')}
            >
              <span>🕸️</span>
              <span>Graph Analysis</span>
            </button>
            <button
              id="nav-btn-cases"
              className={`sidebar-nav-item ${activeNav === 'cases' ? 'active' : ''}`}
              onClick={() => setActiveNav('cases')}
            >
              <span>📁</span>
              <span>Cases</span>
            </button>
            <button
              id="nav-btn-entities"
              className={`sidebar-nav-item ${activeNav === 'entities' ? 'active' : ''}`}
              onClick={() => setActiveNav('entities')}
            >
              <span>👥</span>
              <span>Entities</span>
            </button>
            <button
              id="nav-btn-reports"
              className={`sidebar-nav-item ${activeNav === 'reports' ? 'active' : ''}`}
              onClick={() => setActiveNav('reports')}
            >
              <span>📑</span>
              <span>Reports</span>
            </button>
          </nav>

          {/* Sidebar Footer: Real Health Check Indicator */}
          <div className="sidebar-footer" id="sidebar-footer">
            <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
              <span
                style={{
                  width: '8px',
                  height: '8px',
                  borderRadius: '50%',
                  backgroundColor: apiStatus === 'online' ? STATUS_COLORS.online : STATUS_COLORS.offline,
                  boxShadow: apiStatus === 'online' ? `0 0 8px ${STATUS_COLORS.online}` : `0 0 8px ${STATUS_COLORS.offline}`
                }}
              />
              <div style={{ display: 'flex', flexDirection: 'column' }}>
                <span style={{ fontSize: '0.74rem', fontWeight: 700, color: SURFACE_COLORS.textPrimary }}>
                  {apiStatus === 'online' ? 'System Online' : 'System Offline'}
                </span>
                <span style={{ fontSize: '0.62rem', color: SURFACE_COLORS.textMuted }}>
                  Neo4j: {dbStatus}
                </span>
              </div>
            </div>
          </div>
        </aside>

        {/* =========================================================== */}
        {/* 3. MAIN ROUTE VIEWS                                         */}
        {/* =========================================================== */}
        {activeNav === 'graph' ? (
          /* Primary Route: Graph Analysis & Sidepanel */
          <main className="main-content" id="main-content">
            {/* Center Column: Graph View (top) + BottomWidgetRow (bottom) */}
            <div className="center-column">
              <section className="graph-panel" id="graph-panel">
                <GraphView
                  onSelectNode={handleSelectNode}
                  selectedNodeId={selectedNodeId}
                  highlightIds={highlightIds}
                  filterClusterId={null}
                />
              </section>

              {/* 4 Bottom Widgets Row */}
              <BottomWidgetRow
                onSelectEntity={(id, type) => handleSelectNode(id, type || 'Person')}
                onSelectCase={(id) => handleSelectCase(id)}
                onSelectCluster={(cid, cids) => handleSelectLead(cid, cids)}
              />
            </div>

            {/* Right Collapsible Tabbed Sidebar */}
            <aside className="side-panel" id="side-panel">
              {/* Tab Bar Header */}
              <nav className="side-tabs-header" id="side-tabs-header">
                <button
                  id="tab-btn-inspector"
                  className={`side-tab-btn ${activeTab === 'inspector' ? 'active' : ''}`}
                  onClick={() => setActiveTab('inspector')}
                >
                  <span>🔍</span>
                  <span>Inspect</span>
                </button>
                <button
                  id="tab-btn-leads"
                  className={`side-tab-btn ${activeTab === 'leads' ? 'active' : ''}`}
                  onClick={() => setActiveTab('leads')}
                >
                  <span>🎯</span>
                  <span>Leads</span>
                </button>
                <button
                  id="tab-btn-timeline"
                  className={`side-tab-btn ${activeTab === 'timeline' ? 'active' : ''}`}
                  onClick={() => setActiveTab('timeline')}
                >
                  <span>📅</span>
                  <span>Timeline</span>
                </button>
                <button
                  id="tab-btn-agent"
                  className={`side-tab-btn ${activeTab === 'agent' ? 'active' : ''}`}
                  onClick={() => setActiveTab('agent')}
                >
                  <span>🤖</span>
                  <span>AI Agent</span>
                </button>
                <button
                  id="tab-btn-map"
                  className={`side-tab-btn ${activeTab === 'map' ? 'active' : ''}`}
                  onClick={() => setActiveTab('map')}
                >
                  <span>🗺️</span>
                  <span>Geo Map</span>
                </button>
              </nav>

              {/* Tab Body */}
              <div className="side-tab-content" id="side-tab-content">
                {/* 1. Inspector Tab */}
                {activeTab === 'inspector' && (
                  <InspectorView
                    selectedId={selectedNodeId}
                    selectedType={selectedNodeType}
                    onViewTimeline={handleViewTimeline}
                    onSelectEntity={handleSelectNode}
                  />
                )}

                {/* 2. Leads Tab */}
                {activeTab === 'leads' && (
                  <div id="leads-list-container" style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
                    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                      <div style={{ fontSize: '0.86rem', fontWeight: 700, color: SURFACE_COLORS.textPrimary }}>
                        Ranked MO Syndicate Leads ({leads.length})
                      </div>
                      <span className="badge badge-emerald">DBSCAN + Connected Components</span>
                    </div>

                    {leads.map((lead, idx) => (
                      <LeadCard
                        key={lead.cluster_id}
                        lead={lead}
                        rank={idx + 1}
                        isSelected={selectedLeadCluster === lead.cluster_id}
                        onSelectLead={handleSelectLead}
                      />
                    ))}
                  </div>
                )}

                {/* 3. Timeline Tab */}
                {activeTab === 'timeline' && (
                  <TimelineView
                    caseId={selectedCaseId}
                    onSelectEntity={handleSelectNode}
                  />
                )}

                {/* 4. AI Agent Chat Tab */}
                {activeTab === 'agent' && (
                  <AgentChat
                    onSelectCitation={handleSelectCitation}
                  />
                )}

                {/* 5. Geo Heatmap Tab */}
                {activeTab === 'map' && (
                  <HeatMapView
                    onSelectCase={(cid) => handleSelectCase(cid)}
                    activeCaseId={selectedCaseId}
                  />
                )}
              </div>
            </aside>
          </main>
        ) : activeNav === 'cases' ? (
          /* Cases Directory View */
          <div style={{ flex: 1, padding: '24px', overflowY: 'auto', backgroundColor: SURFACE_COLORS.appBg }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '16px' }}>
              <div>
                <h2 style={{ fontSize: '1.2rem', fontWeight: 800, color: SURFACE_COLORS.textPrimary }}>
                  Cases Directory
                </h2>
                <div style={{ fontSize: '0.78rem', color: SURFACE_COLORS.textSecondary }}>
                  Total {casesList.length} physical FIR and cybercrime records across Varanasi, Lucknow, and Gurugram.
                </div>
              </div>
              <button
                className="btn-primary"
                onClick={() => setActiveNav('graph')}
                style={{ fontSize: '0.78rem' }}
              >
                🕸️ Open Graph View
              </button>
            </div>

            <div className="ui-card" style={{ padding: '0', overflow: 'hidden' }}>
              <table style={{ width: '100%', borderCollapse: 'collapse', textAlign: 'left', fontSize: '0.78rem' }}>
                <thead>
                  <tr style={{ backgroundColor: SURFACE_COLORS.appBg, borderBottom: `1px solid ${SURFACE_COLORS.border}` }}>
                    <th style={{ padding: '10px 14px' }}>Case ID</th>
                    <th style={{ padding: '10px 14px' }}>Title & Location</th>
                    <th style={{ padding: '10px 14px' }}>Domain</th>
                    <th style={{ padding: '10px 14px' }}>Financial Loss</th>
                    <th style={{ padding: '10px 14px' }}>Severity</th>
                    <th style={{ padding: '10px 14px', textAlign: 'right' }}>Actions</th>
                  </tr>
                </thead>
                <tbody>
                  {casesList.map((c) => {
                    const isCyber = (c.type || '').toLowerCase() === 'cyber' || (c.id || '').startsWith('CYBER');
                    const sev = getSeverityLevel(c);
                    return (
                      <tr
                        key={c.id}
                        style={{ borderBottom: `1px solid ${SURFACE_COLORS.borderSubtle}`, cursor: 'pointer' }}
                        onClick={() => handleSelectCase(c.id)}
                        onMouseEnter={(e) => (e.currentTarget.style.backgroundColor = SURFACE_COLORS.appBg)}
                        onMouseLeave={(e) => (e.currentTarget.style.backgroundColor = 'transparent')}
                      >
                        <td style={{ padding: '10px 14px', fontFamily: 'var(--font-mono)', fontWeight: 700 }}>
                          {c.id}
                        </td>
                        <td style={{ padding: '10px 14px' }}>
                          <div style={{ fontWeight: 600, color: SURFACE_COLORS.textPrimary }}>{c.title}</div>
                          <div style={{ fontSize: '0.70rem', color: SURFACE_COLORS.textMuted }}>{c.city} • {c.location_name || 'N/A'}</div>
                        </td>
                        <td style={{ padding: '10px 14px' }}>
                          <span className={`badge ${isCyber ? 'badge-rose' : 'badge-emerald'}`}>
                            {isCyber ? 'Cybercrime' : 'Physical FIR'}
                          </span>
                        </td>
                        <td style={{ padding: '10px 14px', fontWeight: 600 }}>
                          Rs. {Number(c.loss || 0).toLocaleString()}
                        </td>
                        <td style={{ padding: '10px 14px' }}>
                          <span
                            className="badge"
                            style={{
                              backgroundColor: sev.bg,
                              color: sev.color,
                              borderColor: sev.border,
                              fontWeight: 700
                            }}
                          >
                            {sev.level}
                          </span>
                        </td>
                        <td style={{ padding: '10px 14px', textAlign: 'right' }}>
                          <button
                            className="btn-secondary"
                            style={{ fontSize: '0.72rem', padding: '4px 8px' }}
                            onClick={(e) => {
                              e.stopPropagation();
                              handleSelectCase(c.id);
                            }}
                          >
                            Inspect →
                          </button>
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          </div>
        ) : activeNav === 'entities' ? (
          /* Entities Directory View */
          <div style={{ flex: 1, padding: '24px', overflowY: 'auto', backgroundColor: SURFACE_COLORS.appBg }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '16px' }}>
              <div>
                <h2 style={{ fontSize: '1.2rem', fontWeight: 800, color: SURFACE_COLORS.textPrimary }}>
                  Target Entities & Watchlist
                </h2>
                <div style={{ fontSize: '0.78rem', color: SURFACE_COLORS.textSecondary }}>
                  High-centrality kingpins, key operatives, and flagged investigation targets.
                </div>
              </div>
              <button
                className="btn-primary"
                onClick={() => setActiveNav('graph')}
                style={{ fontSize: '0.78rem' }}
              >
                🕸️ Open Graph View
              </button>
            </div>

            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(320px, 1fr))', gap: '14px' }}>
              {topEntities.map((ent) => {
                const risk = getRiskLevel(ent.risk_score || ent.kingpin_score);
                return (
                  <div
                    key={ent.person_id}
                    className="ui-card"
                    style={{
                      cursor: 'pointer',
                      borderLeft: `4px solid ${NODE_COLORS.Person}`,
                      transition: 'transform 0.15s ease, box-shadow 0.15s ease'
                    }}
                    onClick={() => handleSelectNode(ent.person_id, 'Person')}
                    onMouseEnter={(e) => (e.currentTarget.style.transform = 'translateY(-2px)')}
                    onMouseLeave={(e) => (e.currentTarget.style.transform = 'translateY(0)')}
                  >
                    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start' }}>
                      <div>
                        <div style={{ fontSize: '0.94rem', fontWeight: 800, color: SURFACE_COLORS.textPrimary }}>
                          {ent.canonical_name || ent.person_id}
                        </div>
                        <div style={{ fontSize: '0.72rem', color: SURFACE_COLORS.textSecondary, fontFamily: 'var(--font-mono)' }}>
                          {ent.person_id}
                        </div>
                      </div>
                      <span
                        className="badge"
                        style={{
                          backgroundColor: risk.bg,
                          color: risk.color,
                          borderColor: risk.border,
                          fontWeight: 700
                        }}
                      >
                        {risk.level} Risk
                      </span>
                    </div>

                    <div style={{ display: 'flex', gap: '8px', marginTop: '10px', fontSize: '0.74rem' }}>
                      <span className="badge badge-amber">Kingpin: {ent.kingpin_score}</span>
                      {ent.is_community_leader && <span className="badge badge-rose">Syndicate Leader</span>}
                    </div>

                    <div style={{ marginTop: '12px', display: 'flex', justifyContent: 'flex-end' }}>
                      <span style={{ fontSize: '0.72rem', color: STATUS_COLORS.confidenceBar, fontWeight: 600 }}>
                        Inspect Intelligence →
                      </span>
                    </div>
                  </div>
                );
              })}
            </div>
          </div>
        ) : (
          /* Fallback / General Info Views (Home, Investigation, Reports) */
          <div style={{ flex: 1, padding: '32px', overflowY: 'auto', backgroundColor: SURFACE_COLORS.appBg }}>
            <div className="ui-card" style={{ maxWidth: '800px', margin: '0 auto' }}>
              <h2 style={{ fontSize: '1.25rem', fontWeight: 800, color: SURFACE_COLORS.textPrimary, marginBottom: '8px' }}>
                {activeNav === 'home' ? 'Sherlock AI Intelligence Hub' : activeNav === 'investigation' ? 'Investigative Workflow & Leads' : 'Governance & Audit Reports'}
              </h2>
              <p style={{ fontSize: '0.84rem', color: SURFACE_COLORS.textSecondary, lineHeight: 1.6, marginBottom: '16px' }}>
                {activeNav === 'home'
                  ? 'Sherlock AI integrates multi-jurisdictional cyber extortion complaints and physical robbery FIRs into an unified knowledge graph with PageRank kingpin scoring, 2-level MO pattern linkage, and generative AI reasoning.'
                  : activeNav === 'investigation'
                  ? 'Autonomous syndicate lead generation computes connected components across cross-domain shared identifiers, linking cyber and physical crime clusters with calibrated weakest-link confidence.'
                  : 'Operational governance enforces flag-not-accuse principles with immutable SQLite query audit logging, human-in-the-loop entity verification, and legal source compliance.'}
              </p>

              <div style={{ display: 'flex', gap: '10px' }}>
                <button
                  className="btn-primary"
                  onClick={() => setActiveNav('graph')}
                >
                  🕸️ Go to Graph Analysis
                </button>
                <button
                  className="btn-secondary"
                  onClick={() => {
                    setActiveNav('graph');
                    setActiveTab('leads');
                  }}
                >
                  🎯 View Priority Leads
                </button>
              </div>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
