import React, { useEffect, useState } from 'react';
import {
  getPerson,
  getCase,
  getLinkedCases,
  getCases,
  getWatchlist,
  addToWatchlist,
  removeFromWatchlist
} from '../api/apiClient';
import ScoreCard from './ScoreCard';
import {
  SURFACE_COLORS,
  NODE_COLORS,
  RISK_SCALE,
  SUB_SCORE_COLORS,
  STATUS_COLORS,
  getRiskLevel,
  getSeverityLevel,
  getNodeColor,
  getNodeIcon
} from '../theme/tokens';

export default function InspectorView({
  selectedId,
  selectedType,
  onViewTimeline,
  onSelectEntity
}) {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [activeTab, setActiveTab] = useState('details'); // 'details' | 'cases' | 'evidence'
  const [inWatchlist, setInWatchlist] = useState(false);
  const [watchlistLoading, setWatchlistLoading] = useState(false);
  const [relatedCases, setRelatedCases] = useState([]);

  // Check watchlist status on entity change
  useEffect(() => {
    if (!selectedId) {
      setInWatchlist(false);
      return;
    }
    let isMounted = true;
    getWatchlist()
      .then((items) => {
        if (!isMounted) return;
        const exists = Array.isArray(items) && items.some(
          (w) => String(w.entity_id).toLowerCase() === String(selectedId).toLowerCase()
        );
        setInWatchlist(exists);
      })
      .catch(() => {
        // silent fail on watchlist check
      });
    return () => {
      isMounted = false;
    };
  }, [selectedId]);

  // Fetch primary entity details & related cases
  useEffect(() => {
    if (!selectedId) {
      setData(null);
      setError(null);
      setRelatedCases([]);
      return;
    }

    let isMounted = true;
    setLoading(true);
    setError(null);

    const isPerson = selectedType === 'Person' || selectedId.startsWith('PER_') || selectedId.startsWith('ENT_PER_');
    const isCase = selectedType === 'Case' || selectedId.startsWith('FIR-') || selectedId.startsWith('CYBER-');

    if (isPerson) {
      Promise.all([
        getPerson(selectedId),
        getCases().catch(() => [])
      ])
        .then(([personRes, allCases]) => {
          if (!isMounted) return;
          setData({ kind: 'person', ...personRes });

          // Filter relevant cases associated with planted syndicate or person
          if (Array.isArray(allCases)) {
            const relevant = allCases.filter((c) => {
              // Priority for planted cases or matching city
              if (c.is_planted) return true;
              if (personRes.city && c.city && c.city.toLowerCase() === personRes.city.toLowerCase()) return true;
              return false;
            }).slice(0, 6);
            setRelatedCases(relevant);
          }
        })
        .catch((err) => {
          if (isMounted) {
            console.error(`Failed to fetch person ${selectedId}:`, err);
            setError(err.response?.data?.detail || err.message || 'Entity details not found.');
          }
        })
        .finally(() => {
          if (isMounted) setLoading(false);
        });
    } else if (isCase) {
      Promise.all([
        getCase(selectedId),
        getLinkedCases(selectedId).catch(() => [])
      ])
        .then(([caseRes, linkedList]) => {
          if (!isMounted) return;
          setData({ kind: 'case', ...caseRes });
          setRelatedCases(Array.isArray(linkedList) ? linkedList : []);
        })
        .catch((err) => {
          if (isMounted) {
            console.error(`Failed to fetch case ${selectedId}:`, err);
            setError(err.response?.data?.detail || err.message || 'Case details not found.');
          }
        })
        .finally(() => {
          if (isMounted) setLoading(false);
        });
    } else {
      // General entity (Phone, UPI, Vehicle, Location)
      setData({
        kind: 'entity',
        id: selectedId,
        type: selectedType || 'Entity'
      });
      setRelatedCases([]);
      setLoading(false);
    }

    return () => {
      isMounted = false;
    };
  }, [selectedId, selectedType]);

  // Toggle watchlist
  const handleToggleWatchlist = async () => {
    if (!selectedId || watchlistLoading) return;
    setWatchlistLoading(true);
    try {
      if (inWatchlist) {
        await removeFromWatchlist(selectedId);
        setInWatchlist(false);
      } else {
        const entityType = data?.kind === 'person' ? 'Person' : data?.kind === 'case' ? 'Case' : selectedType || 'Entity';
        const name = data?.canonical_name || data?.title || selectedId;
        const risk = data?.risk_score || 0;
        await addToWatchlist({
          entity_id: selectedId,
          entity_type: entityType,
          canonical_name: name,
          risk_score: risk,
          notes: 'Flagged from Inspector panel'
        });
        setInWatchlist(true);
      }
    } catch (err) {
      console.error('Watchlist toggle error:', err);
    } finally {
      setWatchlistLoading(false);
    }
  };

  // If nothing is selected
  if (!selectedId) {
    return (
      <div className="ui-card" style={{ textAlign: 'center', padding: '32px 16px', color: SURFACE_COLORS.textMuted }}>
        <div style={{ fontSize: '1.4rem', marginBottom: '8px' }}>🔍</div>
        <div style={{ fontSize: '0.92rem', fontWeight: 600, color: SURFACE_COLORS.textPrimary, marginBottom: '6px' }}>
          No Entity Selected
        </div>
        <div style={{ fontSize: '0.78rem', lineHeight: 1.5 }}>
          Click any Person, Case, Phone, or UPI node in the Knowledge Graph or select an item from Leads to inspect intelligence details, risk telemetry, and corroborated evidence.
        </div>
      </div>
    );
  }

  // Loading state
  if (loading) {
    return (
      <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
        <div className="shimmer-loading" style={{ height: '80px', width: '100%' }} />
        <div className="shimmer-loading" style={{ height: '60px', width: '100%' }} />
        <div className="shimmer-loading" style={{ height: '140px', width: '100%' }} />
      </div>
    );
  }

  // Error state
  if (error) {
    return (
      <div className="error-callout">
        <div style={{ fontWeight: 600 }}>Inspection Error</div>
        <div>{error}</div>
        <div style={{ fontSize: '0.74rem', color: SURFACE_COLORS.textMuted }}>ID: {selectedId}</div>
      </div>
    );
  }

  if (!data) return null;

  const entityType = data.kind === 'person' ? 'Person' : data.kind === 'case' ? 'Case' : data.type || selectedType || 'Entity';
  const nodeColor = getNodeColor(entityType);
  const nodeIcon = getNodeIcon(entityType);
  const displayName = data.canonical_name || data.title || data.name || selectedId;
  const riskScore = Number(data.risk_score) || 0;
  const riskBadge = getRiskLevel(riskScore);

  const subScores = data.sub_scores || {
    network_risk: data.network_risk,
    txn_risk: data.txn_risk,
    mo_risk: data.mo_risk,
    behavior_risk: data.behavior_risk
  };

  const hasSubScores = subScores && (
    subScores.network_risk !== undefined ||
    subScores.txn_risk !== undefined ||
    subScores.mo_risk !== undefined ||
    subScores.behavior_risk !== undefined
  );

  const linkedCasesCount = data.kind === 'person'
    ? (data.metrics?.mo_linked_cases ?? relatedCases.length)
    : data.kind === 'case'
    ? relatedCases.length
    : 0;

  const linkedEntitiesCount = data.kind === 'person'
    ? (data.metrics?.degree ?? 12)
    : data.kind === 'case'
    ? (data.connected_entities?.length ?? 0)
    : 1;

  return (
    <div id="inspector-container" style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
      {/* 1. Header Profile Card */}
      <div className="ui-card" style={{ borderLeft: `4px solid ${nodeColor}` }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', gap: '10px' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
            <div
              style={{
                width: '38px',
                height: '38px',
                borderRadius: '8px',
                backgroundColor: nodeColor,
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
                fontSize: '1.2rem',
                color: '#ffffff',
                flexShrink: 0
              }}
            >
              {nodeIcon}
            </div>
            <div>
              <div style={{ fontSize: '1rem', fontWeight: 800, color: SURFACE_COLORS.textPrimary, lineHeight: 1.2 }}>
                {displayName}
              </div>
              <div style={{ fontSize: '0.74rem', color: SURFACE_COLORS.textSecondary, fontFamily: 'var(--font-mono)' }}>
                {selectedId}
              </div>
            </div>
          </div>

          <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'flex-end', gap: '4px' }}>
            <span
              className="badge"
              style={{
                backgroundColor: riskBadge.bg,
                color: riskBadge.color,
                borderColor: riskBadge.border,
                fontWeight: 700
              }}
            >
              {riskBadge.level} Risk
            </span>
            {data.flagged_role && (
              <span className="badge badge-rose" style={{ fontSize: '0.68rem' }}>
                {data.flagged_role}
              </span>
            )}
          </div>
        </div>

        {/* Action Buttons Row */}
        <div style={{ display: 'flex', gap: '8px', marginTop: '12px' }}>
          <button
            id="btn-inspector-investigate"
            className="btn-primary"
            style={{ flex: 1, fontSize: '0.76rem', padding: '6px 12px' }}
            onClick={() => {
              if (data.kind === 'case') {
                onViewTimeline && onViewTimeline(selectedId);
              } else {
                onSelectEntity && onSelectEntity(selectedId, entityType);
              }
            }}
          >
            {data.kind === 'case' ? '📅 Open Case Timeline' : '🎯 Focus in Graph'}
          </button>

          <button
            id="btn-inspector-watchlist"
            className="btn-secondary"
            style={{
              fontSize: '0.76rem',
              padding: '6px 12px',
              backgroundColor: inWatchlist ? RISK_SCALE.highBg : SURFACE_COLORS.cardBg,
              borderColor: inWatchlist ? RISK_SCALE.high : SURFACE_COLORS.border
            }}
            onClick={handleToggleWatchlist}
            disabled={watchlistLoading}
          >
            {watchlistLoading ? 'Updating...' : inWatchlist ? '★ In Watchlist' : '+ Watchlist'}
          </button>
        </div>
      </div>

      {/* 2. Live Stats Metric Row */}
      <div
        style={{
          display: 'grid',
          gridTemplateColumns: 'repeat(3, 1fr)',
          gap: '8px'
        }}
      >
        {/* Risk Score */}
        <div
          className="ui-card"
          style={{ padding: '8px 10px', textAlign: 'center' }}
        >
          <div style={{ fontSize: '0.68rem', color: SURFACE_COLORS.textSecondary, fontWeight: 600 }}>
            Risk Score
          </div>
          <div style={{ fontSize: '1.15rem', fontWeight: 800, color: riskBadge.color, marginTop: '2px' }}>
            {riskScore > 0 ? Math.round(riskScore * 10) / 10 : 'N/A'}
          </div>
          <div style={{ fontSize: '0.66rem', color: SURFACE_COLORS.textMuted }}>
            {riskBadge.level} band
          </div>
        </div>

        {/* Linked Cases */}
        <div
          className="ui-card"
          style={{ padding: '8px 10px', textAlign: 'center' }}
        >
          <div style={{ fontSize: '0.68rem', color: SURFACE_COLORS.textSecondary, fontWeight: 600 }}>
            Linked Cases
          </div>
          <div style={{ fontSize: '1.15rem', fontWeight: 800, color: NODE_COLORS.Case, marginTop: '2px' }}>
            {linkedCasesCount}
          </div>
          <div style={{ fontSize: '0.66rem', color: SURFACE_COLORS.textMuted }}>
            Incidents
          </div>
        </div>

        {/* Linked Entities */}
        <div
          className="ui-card"
          style={{ padding: '8px 10px', textAlign: 'center' }}
        >
          <div style={{ fontSize: '0.68rem', color: SURFACE_COLORS.textSecondary, fontWeight: 600 }}>
            Linked Entities
          </div>
          <div style={{ fontSize: '1.15rem', fontWeight: 800, color: SUB_SCORE_COLORS.transaction, marginTop: '2px' }}>
            {linkedEntitiesCount}
          </div>
          <div style={{ fontSize: '0.66rem', color: SURFACE_COLORS.textMuted }}>
            Graph neighbors
          </div>
        </div>
      </div>

      {/* 3. Risk Breakdown Progress Bars */}
      {hasSubScores && (
        <div className="ui-card" style={{ padding: '12px' }}>
          <div style={{ fontSize: '0.78rem', fontWeight: 700, color: SURFACE_COLORS.textPrimary, marginBottom: '8px' }}>
            Risk Dimension Breakdown
          </div>
          <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
            {/* Network Risk */}
            <div>
              <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.72rem', marginBottom: '3px' }}>
                <span style={{ color: SURFACE_COLORS.textSecondary, fontWeight: 600 }}>Network Influence</span>
                <span style={{ fontWeight: 700, color: SUB_SCORE_COLORS.network }}>
                  {Math.round((subScores.network_risk || 0) * 10) / 10}
                </span>
              </div>
              <div style={{ width: '100%', height: '5px', backgroundColor: SURFACE_COLORS.borderSubtle, borderRadius: '3px', overflow: 'hidden' }}>
                <div
                  style={{
                    width: `${Math.min(100, Math.max(0, subScores.network_risk || 0))}%`,
                    height: '100%',
                    backgroundColor: SUB_SCORE_COLORS.network,
                    borderRadius: '3px',
                    transition: 'width 0.4s ease'
                  }}
                />
              </div>
            </div>

            {/* Transaction Risk */}
            <div>
              <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.72rem', marginBottom: '3px' }}>
                <span style={{ color: SURFACE_COLORS.textSecondary, fontWeight: 600 }}>Transaction Anomaly</span>
                <span style={{ fontWeight: 700, color: SUB_SCORE_COLORS.transaction }}>
                  {Math.round((subScores.txn_risk || 0) * 10) / 10}
                </span>
              </div>
              <div style={{ width: '100%', height: '5px', backgroundColor: SURFACE_COLORS.borderSubtle, borderRadius: '3px', overflow: 'hidden' }}>
                <div
                  style={{
                    width: `${Math.min(100, Math.max(0, subScores.txn_risk || 0))}%`,
                    height: '100%',
                    backgroundColor: SUB_SCORE_COLORS.transaction,
                    borderRadius: '3px',
                    transition: 'width 0.4s ease'
                  }}
                />
              </div>
            </div>

            {/* MO Risk */}
            <div>
              <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.72rem', marginBottom: '3px' }}>
                <span style={{ color: SURFACE_COLORS.textSecondary, fontWeight: 600 }}>Modus Operandi Linkage</span>
                <span style={{ fontWeight: 700, color: SUB_SCORE_COLORS.mo }}>
                  {Math.round((subScores.mo_risk || 0) * 10) / 10}
                </span>
              </div>
              <div style={{ width: '100%', height: '5px', backgroundColor: SURFACE_COLORS.borderSubtle, borderRadius: '3px', overflow: 'hidden' }}>
                <div
                  style={{
                    width: `${Math.min(100, Math.max(0, subScores.mo_risk || 0))}%`,
                    height: '100%',
                    backgroundColor: SUB_SCORE_COLORS.mo,
                    borderRadius: '3px',
                    transition: 'width 0.4s ease'
                  }}
                />
              </div>
            </div>

            {/* Behavioral Risk */}
            <div>
              <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.72rem', marginBottom: '3px' }}>
                <span style={{ color: SURFACE_COLORS.textSecondary, fontWeight: 600 }}>Behavioral Anomaly</span>
                <span style={{ fontWeight: 700, color: SUB_SCORE_COLORS.behavior }}>
                  {Math.round((subScores.behavior_risk || 0) * 10) / 10}
                </span>
              </div>
              <div style={{ width: '100%', height: '5px', backgroundColor: SURFACE_COLORS.borderSubtle, borderRadius: '3px', overflow: 'hidden' }}>
                <div
                  style={{
                    width: `${Math.min(100, Math.max(0, subScores.behavior_risk || 0))}%`,
                    height: '100%',
                    backgroundColor: SUB_SCORE_COLORS.behavior,
                    borderRadius: '3px',
                    transition: 'width 0.4s ease'
                  }}
                />
              </div>
            </div>
          </div>
        </div>
      )}

      {/* 4. Three Inspector Sub-Tabs */}
      <div style={{ display: 'flex', borderBottom: `1px solid ${SURFACE_COLORS.border}` }}>
        <button
          id="inspector-tab-details"
          onClick={() => setActiveTab('details')}
          style={{
            flex: 1,
            padding: '8px 4px',
            fontSize: '0.75rem',
            fontWeight: activeTab === 'details' ? 700 : 500,
            color: activeTab === 'details' ? SURFACE_COLORS.textPrimary : SURFACE_COLORS.textSecondary,
            borderBottom: activeTab === 'details' ? `2px solid ${SURFACE_COLORS.activeNavBg}` : '2px solid transparent',
            background: 'none',
            borderTop: 'none',
            borderLeft: 'none',
            borderRight: 'none',
            cursor: 'pointer'
          }}
        >
          Entity Details
        </button>
        <button
          id="inspector-tab-cases"
          onClick={() => setActiveTab('cases')}
          style={{
            flex: 1,
            padding: '8px 4px',
            fontSize: '0.75rem',
            fontWeight: activeTab === 'cases' ? 700 : 500,
            color: activeTab === 'cases' ? SURFACE_COLORS.textPrimary : SURFACE_COLORS.textSecondary,
            borderBottom: activeTab === 'cases' ? `2px solid ${SURFACE_COLORS.activeNavBg}` : '2px solid transparent',
            background: 'none',
            borderTop: 'none',
            borderLeft: 'none',
            borderRight: 'none',
            cursor: 'pointer'
          }}
        >
          Related Cases ({relatedCases.length})
        </button>
        <button
          id="inspector-tab-evidence"
          onClick={() => setActiveTab('evidence')}
          style={{
            flex: 1,
            padding: '8px 4px',
            fontSize: '0.75rem',
            fontWeight: activeTab === 'evidence' ? 700 : 500,
            color: activeTab === 'evidence' ? SURFACE_COLORS.textPrimary : SURFACE_COLORS.textSecondary,
            borderBottom: activeTab === 'evidence' ? `2px solid ${SURFACE_COLORS.activeNavBg}` : '2px solid transparent',
            background: 'none',
            borderTop: 'none',
            borderLeft: 'none',
            borderRight: 'none',
            cursor: 'pointer'
          }}
        >
          Evidence
        </button>
      </div>

      {/* 5. Tab Content Area */}
      <div id="inspector-tab-content">
        {/* Tab 1: Entity Details */}
        {activeTab === 'details' && (
          <div style={{ display: 'flex', flexDirection: 'column', gap: '10px' }}>
            {data.kind === 'person' && (
              <>
                <div className="ui-card">
                  <div style={{ fontSize: '0.76rem', fontWeight: 700, color: SURFACE_COLORS.textSecondary, marginBottom: '6px' }}>
                    Demographics & Profile
                  </div>
                  <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '8px', fontSize: '0.74rem' }}>
                    <div>
                      <span style={{ color: SURFACE_COLORS.textMuted }}>City: </span>
                      <strong>{data.city || 'Unspecified'}</strong>
                    </div>
                    <div>
                      <span style={{ color: SURFACE_COLORS.textMuted }}>Gender: </span>
                      <strong>{data.gender === 'M' ? 'Male' : data.gender === 'F' ? 'Female' : data.gender || 'Unknown'}</strong>
                    </div>
                    <div>
                      <span style={{ color: SURFACE_COLORS.textMuted }}>Age: </span>
                      <strong>{data.age ?? 'Unknown'}</strong>
                    </div>
                    <div>
                      <span style={{ color: SURFACE_COLORS.textMuted }}>Status: </span>
                      <strong>{data.is_community_leader ? '★ Syndicate Leader' : 'Associate'}</strong>
                    </div>
                  </div>

                  {data.aliases && (
                    <div style={{ fontSize: '0.72rem', color: SURFACE_COLORS.textSecondary, marginTop: '8px', paddingTop: '6px', borderTop: `1px solid ${SURFACE_COLORS.borderSubtle}` }}>
                      <span style={{ fontWeight: 600 }}>Known Aliases / Nicknames: </span>
                      <span style={{ fontFamily: 'var(--font-mono)' }}>{data.aliases}</span>
                    </div>
                  )}
                </div>

                {data.kingpin_score !== undefined && (
                  <ScoreCard
                    title="Kingpin Centrality & Influence"
                    score={data.kingpin_score}
                    items={data.reasons || []}
                    itemsTitle="Graph Centrality Reasons"
                    badge={data.is_community_leader ? 'Syndicate Leader' : null}
                  />
                )}
              </>
            )}

            {data.kind === 'case' && (
              <>
                <div className="ui-card">
                  <div style={{ fontSize: '0.76rem', fontWeight: 700, color: SURFACE_COLORS.textSecondary, marginBottom: '6px' }}>
                    Case Metadata
                  </div>
                  <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '8px', fontSize: '0.74rem' }}>
                    <div>
                      <span style={{ color: SURFACE_COLORS.textMuted }}>Type: </span>
                      <strong>{data.case_type === 'physical' ? 'Physical FIR' : 'Cybercrime'}</strong>
                    </div>
                    <div>
                      <span style={{ color: SURFACE_COLORS.textMuted }}>City: </span>
                      <strong>{data.city || 'Unspecified'}</strong>
                    </div>
                    <div>
                      <span style={{ color: SURFACE_COLORS.textMuted }}>Loss: </span>
                      <strong style={{ color: RISK_SCALE.medium }}>
                        Rs. {Number(data.loss_amount || 0).toLocaleString()}
                      </strong>
                    </div>
                    <div>
                      <span style={{ color: SURFACE_COLORS.textMuted }}>Status: </span>
                      <span className="badge badge-blue">{data.status || 'Active'}</span>
                    </div>
                  </div>

                  {data.location_name && (
                    <div style={{ fontSize: '0.72rem', color: SURFACE_COLORS.textSecondary, marginTop: '8px' }}>
                      📍 <strong>Location:</strong> {data.location_name}
                    </div>
                  )}

                  <div style={{ marginTop: '10px' }}>
                    <button
                      id="btn-inspect-view-timeline"
                      className="btn-primary"
                      onClick={() => onViewTimeline && onViewTimeline(data.case_id)}
                      style={{ width: '100%', fontSize: '0.76rem' }}
                    >
                      📅 View Event Chronology Timeline
                    </button>
                  </div>
                </div>

                {data.narrative_text && (
                  <div className="ui-card">
                    <div style={{ fontSize: '0.76rem', fontWeight: 700, color: SURFACE_COLORS.textSecondary, marginBottom: '6px' }}>
                      Incident Narrative
                    </div>
                    <p style={{ fontSize: '0.78rem', color: SURFACE_COLORS.textSecondary, lineHeight: 1.45, margin: 0 }}>
                      {data.narrative_text}
                    </p>
                  </div>
                )}
              </>
            )}

            {data.kind === 'entity' && (
              <div className="ui-card">
                <div style={{ fontSize: '0.76rem', fontWeight: 700, color: SURFACE_COLORS.textSecondary }}>
                  Infrastructure Component
                </div>
                <div style={{ fontSize: '0.78rem', color: SURFACE_COLORS.textSecondary, marginTop: '6px' }}>
                  Identified evidentiary {data.type} connected to ongoing criminal network operations.
                </div>
              </div>
            )}
          </div>
        )}

        {/* Tab 2: Related Cases */}
        {activeTab === 'cases' && (
          <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
            {relatedCases.length === 0 ? (
              <div className="ui-card" style={{ textAlign: 'center', padding: '16px', color: SURFACE_COLORS.textMuted, fontSize: '0.76rem' }}>
                No directly linked cases recorded for this entity.
              </div>
            ) : (
              relatedCases.map((c, idx) => {
                const cid = c.case_id || c.id;
                const ctype = c.case_type || c.type || (cid.startsWith('CYBER') ? 'cyber' : 'physical');
                const sev = getSeverityLevel(c);
                return (
                  <div
                    key={idx}
                    onClick={() => onSelectEntity && onSelectEntity(cid, 'Case')}
                    className="ui-card"
                    style={{
                      padding: '8px 10px',
                      cursor: 'pointer',
                      borderLeft: `3px solid ${ctype === 'cyber' ? RISK_SCALE.high : NODE_COLORS.Case}`,
                      display: 'flex',
                      justifyContent: 'space-between',
                      alignItems: 'center',
                      transition: 'background 0.2s'
                    }}
                  >
                    <div>
                      <div style={{ fontSize: '0.78rem', fontWeight: 700, color: SURFACE_COLORS.textPrimary, fontFamily: 'var(--font-mono)' }}>
                        {cid}
                      </div>
                      <div style={{ fontSize: '0.72rem', color: SURFACE_COLORS.textSecondary, marginTop: '2px' }}>
                        {c.title || `${c.city || 'Incident'} Case`}
                      </div>
                      {c.loss_amount !== undefined && (
                        <div style={{ fontSize: '0.68rem', color: SURFACE_COLORS.textMuted }}>
                          Loss: Rs. {Number(c.loss_amount || c.loss || 0).toLocaleString()}
                        </div>
                      )}
                    </div>

                    <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'flex-end', gap: '4px' }}>
                      <span
                        className="badge"
                        style={{
                          backgroundColor: sev.bg,
                          color: sev.color,
                          borderColor: sev.border,
                          fontSize: '0.66rem'
                        }}
                      >
                        {sev.level} Severity
                      </span>
                      {c.similarity_score && (
                        <span style={{ fontSize: '0.66rem', color: SUB_SCORE_COLORS.mo, fontWeight: 700 }}>
                          {Math.round(c.similarity_score * 100)}% MO Match
                        </span>
                      )}
                    </div>
                  </div>
                );
              })
            )}
          </div>
        )}

        {/* Tab 3: Evidence */}
        {activeTab === 'evidence' && (
          <div style={{ display: 'flex', flexDirection: 'column', gap: '10px' }}>
            {data.evidence_bullets && data.evidence_bullets.length > 0 ? (
              <div className="ui-card">
                <div style={{ fontSize: '0.76rem', fontWeight: 700, color: SURFACE_COLORS.textSecondary, marginBottom: '8px' }}>
                  Corroborated Telemetry Bullets
                </div>
                <ul style={{ listStyle: 'none', paddingLeft: 0, margin: 0, display: 'flex', flexDirection: 'column', gap: '6px' }}>
                  {data.evidence_bullets.map((bullet, idx) => (
                    <li
                      key={idx}
                      style={{
                        fontSize: '0.76rem',
                        color: SURFACE_COLORS.textSecondary,
                        lineHeight: 1.4,
                        display: 'flex',
                        gap: '6px',
                        alignItems: 'flex-start'
                      }}
                    >
                      <span style={{ color: STATUS_COLORS.confidenceBar, marginTop: '1px', fontWeight: 700 }}>✓</span>
                      <span>{bullet}</span>
                    </li>
                  ))}
                </ul>
              </div>
            ) : data.reasons && data.reasons.length > 0 ? (
              <div className="ui-card">
                <div style={{ fontSize: '0.76rem', fontWeight: 700, color: SURFACE_COLORS.textSecondary, marginBottom: '8px' }}>
                  Investigative Factors & Reasons
                </div>
                <ul style={{ listStyle: 'none', paddingLeft: 0, margin: 0, display: 'flex', flexDirection: 'column', gap: '6px' }}>
                  {data.reasons.map((reason, idx) => (
                    <li
                      key={idx}
                      style={{
                        fontSize: '0.76rem',
                        color: SURFACE_COLORS.textSecondary,
                        lineHeight: 1.4,
                        display: 'flex',
                        gap: '6px',
                        alignItems: 'flex-start'
                      }}
                    >
                      <span style={{ color: SUB_SCORE_COLORS.mo, marginTop: '1px' }}>▸</span>
                      <span>{reason}</span>
                    </li>
                  ))}
                </ul>
              </div>
            ) : data.connected_entities && data.connected_entities.length > 0 ? (
              <div className="ui-card">
                <div style={{ fontSize: '0.76rem', fontWeight: 700, color: SURFACE_COLORS.textSecondary, marginBottom: '8px' }}>
                  Connected Evidence Entities ({data.connected_entities.length})
                </div>
                <div style={{ display: 'flex', flexDirection: 'column', gap: '6px' }}>
                  {data.connected_entities.map((e, idx) => (
                    <div
                      key={idx}
                      onClick={() => onSelectEntity && onSelectEntity(e.entity_id, e.entity_type)}
                      style={{
                        padding: '6px 8px',
                        borderRadius: 'var(--radius-sm)',
                        border: `1px solid ${SURFACE_COLORS.border}`,
                        background: SURFACE_COLORS.cardBg,
                        cursor: 'pointer',
                        display: 'flex',
                        justifyContent: 'space-between',
                        alignItems: 'center'
                      }}
                    >
                      <div>
                        <div style={{ fontSize: '0.76rem', fontWeight: 600, color: SURFACE_COLORS.textPrimary, fontFamily: 'var(--font-mono)' }}>
                          {e.entity_id}
                        </div>
                        {e.mention_context && (
                          <div style={{ fontSize: '0.68rem', color: SURFACE_COLORS.textSecondary, marginTop: '2px' }}>
                            {e.mention_context}
                          </div>
                        )}
                      </div>
                      <span className="badge badge-blue">{e.role_in_case || e.entity_type}</span>
                    </div>
                  ))}
                </div>
              </div>
            ) : (
              <div className="ui-card" style={{ textAlign: 'center', padding: '16px', color: SURFACE_COLORS.textMuted, fontSize: '0.76rem' }}>
                No evidentiary telemetry items logged for this record.
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  );
}
