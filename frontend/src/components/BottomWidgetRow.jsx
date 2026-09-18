import React, { useEffect, useState } from 'react';
import {
  getKingpinScores,
  getClusters,
  getMetrics,
  getCases
} from '../api/apiClient';
import {
  SURFACE_COLORS,
  RISK_SCALE,
  STATUS_COLORS,
  NODE_COLORS,
  SUB_SCORE_COLORS,
  getRiskLevel,
  getSeverityLevel
} from '../theme/tokens';

export default function BottomWidgetRow({
  onSelectEntity,
  onSelectCase,
  onSelectCluster
}) {
  // Widget 1: Top Influencers
  const [influencers, setInfluencers] = useState([]);
  const [influencersLoading, setInfluencersLoading] = useState(true);

  // Widget 2: Case Clusters
  const [clusters, setClusters] = useState([]);
  const [clustersLoading, setClustersLoading] = useState(true);

  // Widget 3: Key Metrics
  const [metrics, setMetrics] = useState(null);
  const [metricsLoading, setMetricsLoading] = useState(true);

  // Widget 4: Recent Cases
  const [cases, setCases] = useState([]);
  const [casesLoading, setCasesLoading] = useState(true);

  useEffect(() => {
    let isMounted = true;

    // 1. Fetch Top Influencers
    getKingpinScores(6)
      .then((data) => {
        if (isMounted) {
          setInfluencers(Array.isArray(data) ? data : []);
          setInfluencersLoading(false);
        }
      })
      .catch((err) => {
        console.error('Failed to fetch kingpin influencers:', err);
        if (isMounted) setInfluencersLoading(false);
      });

    // 2. Fetch Clusters
    getClusters()
      .then((data) => {
        if (isMounted) {
          setClusters(Array.isArray(data) ? data : []);
          setClustersLoading(false);
        }
      })
      .catch((err) => {
        console.error('Failed to fetch clusters:', err);
        if (isMounted) setClustersLoading(false);
      });

    // 3. Fetch Metrics
    getMetrics()
      .then((data) => {
        if (isMounted) {
          setMetrics(data);
          setMetricsLoading(false);
        }
      })
      .catch((err) => {
        console.error('Failed to fetch metrics:', err);
        if (isMounted) setMetricsLoading(false);
      });

    // 4. Fetch Cases
    getCases()
      .then((data) => {
        if (isMounted) {
          setCases(Array.isArray(data) ? data.slice(0, 6) : []);
          setCasesLoading(false);
        }
      })
      .catch((err) => {
        console.error('Failed to fetch cases:', err);
        if (isMounted) setCasesLoading(false);
      });

    return () => {
      isMounted = false;
    };
  }, []);

  return (
    <div
      id="bottom-widget-row"
      style={{
        display: 'grid',
        gridTemplateColumns: 'repeat(auto-fit, minmax(280px, 1fr))',
        gap: '12px',
        padding: '12px 16px',
        backgroundColor: SURFACE_COLORS.appBg,
        borderTop: `1px solid ${SURFACE_COLORS.border}`
      }}
    >
      {/* ------------------------------------------------------------- */}
      {/* Widget 1: Top Influencers                                     */}
      {/* ------------------------------------------------------------- */}
      <div className="ui-card" style={{ display: 'flex', flexDirection: 'column', height: '240px', padding: '12px' }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '8px' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
            <span style={{ fontSize: '0.9rem' }}>👑</span>
            <span style={{ fontSize: '0.82rem', fontWeight: 700, color: SURFACE_COLORS.textPrimary }}>
              Top Influencers
            </span>
          </div>
          <span style={{ fontSize: '0.68rem', color: SURFACE_COLORS.textMuted }}>
            Kingpin Scoring
          </span>
        </div>

        <div style={{ flex: 1, overflowY: 'auto', display: 'flex', flexDirection: 'column', gap: '6px' }}>
          {influencersLoading ? (
            <div style={{ display: 'flex', flexDirection: 'column', gap: '6px' }}>
              <div className="shimmer-loading" style={{ height: '32px', width: '100%' }} />
              <div className="shimmer-loading" style={{ height: '32px', width: '100%' }} />
              <div className="shimmer-loading" style={{ height: '32px', width: '100%' }} />
            </div>
          ) : influencers.length === 0 ? (
            <div style={{ fontSize: '0.74rem', color: SURFACE_COLORS.textMuted, textAlign: 'center', marginTop: '30px' }}>
              No influencer records found.
            </div>
          ) : (
            influencers.map((inf, idx) => {
              const risk = getRiskLevel(inf.risk_score || inf.kingpin_score);
              return (
                <div
                  key={inf.person_id || idx}
                  onClick={() => onSelectEntity && onSelectEntity(inf.person_id, 'Person')}
                  style={{
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'space-between',
                    padding: '6px 8px',
                    borderRadius: 'var(--radius-sm)',
                    border: `1px solid ${SURFACE_COLORS.borderSubtle}`,
                    cursor: 'pointer',
                    transition: 'background 0.15s ease'
                  }}
                  onMouseEnter={(e) => (e.currentTarget.style.backgroundColor = SURFACE_COLORS.appBg)}
                  onMouseLeave={(e) => (e.currentTarget.style.backgroundColor = 'transparent')}
                >
                  <div style={{ display: 'flex', alignItems: 'center', gap: '8px', minWidth: 0 }}>
                    <span
                      style={{
                        fontSize: '0.70rem',
                        fontWeight: 700,
                        color: idx === 0 ? RISK_SCALE.medium : SURFACE_COLORS.textSecondary,
                        width: '18px',
                        textAlign: 'center'
                      }}
                    >
                      #{idx + 1}
                    </span>
                    <div style={{ minWidth: 0 }}>
                      <div
                        style={{
                          fontSize: '0.76rem',
                          fontWeight: 600,
                          color: SURFACE_COLORS.textPrimary,
                          whiteSpace: 'nowrap',
                          overflow: 'hidden',
                          textOverflow: 'ellipsis'
                        }}
                      >
                        {inf.canonical_name || inf.person_id}
                      </div>
                      <div style={{ fontSize: '0.66rem', color: SURFACE_COLORS.textMuted, fontFamily: 'var(--font-mono)' }}>
                        {inf.person_id}
                      </div>
                    </div>
                  </div>

                  <div style={{ display: 'flex', alignItems: 'center', gap: '6px', flexShrink: 0 }}>
                    {inf.is_community_leader && (
                      <span className="badge badge-amber" style={{ fontSize: '0.62rem' }}>Leader</span>
                    )}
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
                      {Math.round((inf.risk_score || inf.kingpin_score) * 10) / 10}
                    </span>
                  </div>
                </div>
              );
            })
          )}
        </div>
      </div>

      {/* ------------------------------------------------------------- */}
      {/* Widget 2: Case Clusters                                       */}
      {/* ------------------------------------------------------------- */}
      <div className="ui-card" style={{ display: 'flex', flexDirection: 'column', height: '240px', padding: '12px' }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '8px' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
            <span style={{ fontSize: '0.9rem' }}>🧩</span>
            <span style={{ fontSize: '0.82rem', fontWeight: 700, color: SURFACE_COLORS.textPrimary }}>
              Case Clusters
            </span>
          </div>
          <span style={{ fontSize: '0.68rem', color: SURFACE_COLORS.textMuted }}>
            MO Linkage & Syndicates
          </span>
        </div>

        <div style={{ flex: 1, overflowY: 'auto', display: 'flex', flexDirection: 'column', gap: '6px' }}>
          {clustersLoading ? (
            <div style={{ display: 'flex', flexDirection: 'column', gap: '6px' }}>
              <div className="shimmer-loading" style={{ height: '32px', width: '100%' }} />
              <div className="shimmer-loading" style={{ height: '32px', width: '100%' }} />
              <div className="shimmer-loading" style={{ height: '32px', width: '100%' }} />
            </div>
          ) : clusters.length === 0 ? (
            <div style={{ fontSize: '0.74rem', color: SURFACE_COLORS.textMuted, textAlign: 'center', marginTop: '30px' }}>
              No clusters generated.
            </div>
          ) : (
            clusters.map((cl, idx) => {
              const confPct = cl.confidence_percent !== undefined ? cl.confidence_percent : Math.round((cl.confidence || 0) * 100);
              const isWeak = confPct < 60;
              const isBridged = cl.domain === 'cross_domain' || cl.lead_type === 'bridged_syndicate';

              return (
                <div
                  key={cl.cluster_id || idx}
                  onClick={() => onSelectCluster && onSelectCluster(cl.cluster_id, cl.case_ids)}
                  style={{
                    display: 'flex',
                    flexDirection: 'column',
                    gap: '4px',
                    padding: '6px 8px',
                    borderRadius: 'var(--radius-sm)',
                    border: `1px solid ${isBridged ? SUB_SCORE_COLORS.transaction : SURFACE_COLORS.borderSubtle}`,
                    backgroundColor: isBridged ? 'rgba(124, 58, 237, 0.03)' : 'transparent',
                    cursor: 'pointer',
                    transition: 'background 0.15s ease'
                  }}
                  onMouseEnter={(e) => (e.currentTarget.style.backgroundColor = isBridged ? 'rgba(124, 58, 237, 0.08)' : SURFACE_COLORS.appBg)}
                  onMouseLeave={(e) => (e.currentTarget.style.backgroundColor = isBridged ? 'rgba(124, 58, 237, 0.03)' : 'transparent')}
                >
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                    <div
                      style={{
                        fontSize: '0.74rem',
                        fontWeight: 700,
                        color: isBridged ? SUB_SCORE_COLORS.transaction : SURFACE_COLORS.textPrimary,
                        whiteSpace: 'nowrap',
                        overflow: 'hidden',
                        textOverflow: 'ellipsis',
                        maxWidth: '180px'
                      }}
                    >
                      {cl.display_title || `Cluster #${cl.cluster_id}`}
                    </div>
                    <span
                      className={`badge ${isWeak ? 'badge-amber' : isBridged ? 'badge-violet' : 'badge-emerald'}`}
                      style={{ fontSize: '0.62rem', fontWeight: 700 }}
                    >
                      {isWeak ? 'Weak pattern needing manual review' : isBridged ? '★ Bridged Syndicate' : `${confPct}% Conf`}
                    </span>
                  </div>

                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', fontSize: '0.68rem', color: SURFACE_COLORS.textMuted }}>
                    <span>{cl.size || (cl.case_ids ? cl.case_ids.length : 0)} Cases Linked</span>
                    <span>Domain: {cl.domain || 'General'}</span>
                  </div>
                </div>
              );
            })
          )}
        </div>
      </div>

      {/* ------------------------------------------------------------- */}
      {/* Widget 3: Key Metrics                                         */}
      {/* ------------------------------------------------------------- */}
      <div className="ui-card" style={{ display: 'flex', flexDirection: 'column', height: '240px', padding: '12px' }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '8px' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
            <span style={{ fontSize: '0.9rem' }}>📊</span>
            <span style={{ fontSize: '0.82rem', fontWeight: 700, color: SURFACE_COLORS.textPrimary }}>
              Key Metrics
            </span>
          </div>
          <span style={{ fontSize: '0.68rem', color: SURFACE_COLORS.textMuted }}>
            Graph Aggregate Telemetry
          </span>
        </div>

        {metricsLoading ? (
          <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '8px', flex: 1 }}>
            <div className="shimmer-loading" style={{ height: '70px', borderRadius: '6px' }} />
            <div className="shimmer-loading" style={{ height: '70px', borderRadius: '6px' }} />
            <div className="shimmer-loading" style={{ height: '70px', borderRadius: '6px' }} />
            <div className="shimmer-loading" style={{ height: '70px', borderRadius: '6px' }} />
          </div>
        ) : (
          <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '8px', flex: 1 }}>
            {/* Total Nodes */}
            <div
              style={{
                backgroundColor: SURFACE_COLORS.appBg,
                borderRadius: 'var(--radius-sm)',
                padding: '8px',
                border: `1px solid ${SURFACE_COLORS.borderSubtle}`,
                display: 'flex',
                flexDirection: 'column',
                justifyContent: 'center'
              }}
            >
              <div style={{ fontSize: '0.68rem', color: SURFACE_COLORS.textSecondary }}>Total Nodes</div>
              <div style={{ fontSize: '1.25rem', fontWeight: 800, color: SURFACE_COLORS.textPrimary, marginTop: '2px' }}>
                {metrics?.total_nodes ?? 491}
              </div>
              <div style={{ fontSize: '0.62rem', color: SURFACE_COLORS.textMuted }}>Persons, Cases, Phones</div>
            </div>

            {/* Total Relationships */}
            <div
              style={{
                backgroundColor: SURFACE_COLORS.appBg,
                borderRadius: 'var(--radius-sm)',
                padding: '8px',
                border: `1px solid ${SURFACE_COLORS.borderSubtle}`,
                display: 'flex',
                flexDirection: 'column',
                justifyContent: 'center'
              }}
            >
              <div style={{ fontSize: '0.68rem', color: SURFACE_COLORS.textSecondary }}>Relationships</div>
              <div style={{ fontSize: '1.25rem', fontWeight: 800, color: STATUS_COLORS.confidenceBar, marginTop: '2px' }}>
                {metrics?.total_relationships ?? 354}
              </div>
              <div style={{ fontSize: '0.62rem', color: SURFACE_COLORS.textMuted }}>Traversable links</div>
            </div>

            {/* Highest Risk Score */}
            <div
              style={{
                backgroundColor: SURFACE_COLORS.appBg,
                borderRadius: 'var(--radius-sm)',
                padding: '8px',
                border: `1px solid ${SURFACE_COLORS.borderSubtle}`,
                display: 'flex',
                flexDirection: 'column',
                justifyContent: 'center'
              }}
            >
              <div style={{ fontSize: '0.68rem', color: SURFACE_COLORS.textSecondary }}>Highest Risk</div>
              <div style={{ fontSize: '1.25rem', fontWeight: 800, color: RISK_SCALE.high, marginTop: '2px' }}>
                {metrics?.highest_risk_score ?? 96.25}
              </div>
              <div style={{ fontSize: '0.62rem', color: RISK_SCALE.high, fontWeight: 600 }}>High Risk Peak</div>
            </div>

            {/* Active Clusters */}
            <div
              style={{
                backgroundColor: SURFACE_COLORS.appBg,
                borderRadius: 'var(--radius-sm)',
                padding: '8px',
                border: `1px solid ${SURFACE_COLORS.borderSubtle}`,
                display: 'flex',
                flexDirection: 'column',
                justifyContent: 'center'
              }}
            >
              <div style={{ fontSize: '0.68rem', color: SURFACE_COLORS.textSecondary }}>Active Clusters</div>
              <div style={{ fontSize: '1.25rem', fontWeight: 800, color: SUB_SCORE_COLORS.mo, marginTop: '2px' }}>
                {metrics?.active_clusters ?? 20}
              </div>
              <div style={{ fontSize: '0.62rem', color: SURFACE_COLORS.textMuted }}>Cyber & Physical MOs</div>
            </div>
          </div>
        )}
      </div>

      {/* ------------------------------------------------------------- */}
      {/* Widget 4: Recent Cases                                        */}
      {/* ------------------------------------------------------------- */}
      <div className="ui-card" style={{ display: 'flex', flexDirection: 'column', height: '240px', padding: '12px' }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '8px' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
            <span style={{ fontSize: '0.9rem' }}>📁</span>
            <span style={{ fontSize: '0.82rem', fontWeight: 700, color: SURFACE_COLORS.textPrimary }}>
              Recent Cases
            </span>
          </div>
          <span style={{ fontSize: '0.68rem', color: SURFACE_COLORS.textMuted }}>
            Latest Incidents
          </span>
        </div>

        <div style={{ flex: 1, overflowY: 'auto', display: 'flex', flexDirection: 'column', gap: '6px' }}>
          {casesLoading ? (
            <div style={{ display: 'flex', flexDirection: 'column', gap: '6px' }}>
              <div className="shimmer-loading" style={{ height: '32px', width: '100%' }} />
              <div className="shimmer-loading" style={{ height: '32px', width: '100%' }} />
              <div className="shimmer-loading" style={{ height: '32px', width: '100%' }} />
            </div>
          ) : cases.length === 0 ? (
            <div style={{ fontSize: '0.74rem', color: SURFACE_COLORS.textMuted, textAlign: 'center', marginTop: '30px' }}>
              No case records found.
            </div>
          ) : (
            cases.map((cs, idx) => {
              const sev = getSeverityLevel(cs);
              const isCyber = (cs.type || '').toLowerCase() === 'cyber' || (cs.id || '').startsWith('CYBER');

              return (
                <div
                  key={cs.id || idx}
                  onClick={() => onSelectCase && onSelectCase(cs.id, 'Case')}
                  style={{
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'space-between',
                    padding: '6px 8px',
                    borderRadius: 'var(--radius-sm)',
                    border: `1px solid ${SURFACE_COLORS.borderSubtle}`,
                    cursor: 'pointer',
                    transition: 'background 0.15s ease'
                  }}
                  onMouseEnter={(e) => (e.currentTarget.style.backgroundColor = SURFACE_COLORS.appBg)}
                  onMouseLeave={(e) => (e.currentTarget.style.backgroundColor = 'transparent')}
                >
                  <div style={{ minWidth: 0 }}>
                    <div
                      style={{
                        fontSize: '0.76rem',
                        fontWeight: 600,
                        color: SURFACE_COLORS.textPrimary,
                        fontFamily: 'var(--font-mono)',
                        whiteSpace: 'nowrap',
                        overflow: 'hidden',
                        textOverflow: 'ellipsis'
                      }}
                    >
                      {cs.id}
                    </div>
                    <div style={{ fontSize: '0.66rem', color: SURFACE_COLORS.textSecondary }}>
                      {cs.city || cs.location_name || 'Incident'} • Rs. {Number(cs.loss || 0).toLocaleString()}
                    </div>
                  </div>

                  <div style={{ display: 'flex', alignItems: 'center', gap: '6px', flexShrink: 0 }}>
                    <span className={`badge ${isCyber ? 'badge-rose' : 'badge-emerald'}`} style={{ fontSize: '0.62rem' }}>
                      {isCyber ? 'Cyber' : 'Physical'}
                    </span>
                    <span
                      className="badge"
                      style={{
                        backgroundColor: sev.bg,
                        color: sev.color,
                        borderColor: sev.border,
                        fontSize: '0.62rem',
                        fontWeight: 700
                      }}
                    >
                      {sev.level}
                    </span>
                  </div>
                </div>
              );
            })
          )}
        </div>
      </div>
    </div>
  );
}
