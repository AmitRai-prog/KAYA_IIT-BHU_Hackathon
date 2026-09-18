import React from 'react';
import {
  SURFACE_COLORS,
  RISK_SCALE,
  STATUS_COLORS,
  NODE_COLORS
} from '../theme/tokens';

export default function LeadCard({
  lead,
  rank = 1,
  isSelected = false,
  onSelectLead
}) {
  if (!lead) return null;

  const { cluster_id, case_ids = [], confidence = 0, evidence = [], description = '' } = lead;
  const numCases = case_ids.length;
  const confRounded = Math.round(confidence * 10) / 10;
  const isTopLead = rank === 1;

  const handleClick = () => {
    if (onSelectLead) {
      onSelectLead(cluster_id, case_ids);
    }
  };

  return (
    <div
      className="ui-card"
      id={`lead-card-cluster-${cluster_id}`}
      style={{
        cursor: 'pointer',
        borderColor: isSelected
          ? STATUS_COLORS.confidenceBar
          : isTopLead
          ? RISK_SCALE.mediumBorder
          : SURFACE_COLORS.border,
        backgroundColor: isSelected
          ? 'rgba(37, 99, 235, 0.04)'
          : isTopLead
          ? RISK_SCALE.mediumBg
          : SURFACE_COLORS.cardBg,
        boxShadow: isSelected ? `0 0 0 1px ${STATUS_COLORS.confidenceBar}` : SURFACE_COLORS.shadowCard,
        transition: 'all 0.2s ease'
      }}
      onClick={handleClick}
    >
      {/* Top Header */}
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '8px' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
          <span
            className={`badge ${isTopLead ? 'badge-amber' : 'badge-blue'}`}
            style={{ fontWeight: 800, fontSize: '0.74rem' }}
          >
            #{rank} {isTopLead && '★ PRIORITY LEAD'}
          </span>
          <span style={{ fontSize: '0.82rem', fontWeight: 700, color: SURFACE_COLORS.textPrimary }}>
            Cluster #{cluster_id}
          </span>
        </div>
        <span className="badge badge-emerald">
          {numCases} Cases Linked
        </span>
      </div>

      {/* Confidence Bar */}
      <div style={{ marginBottom: '10px' }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.72rem', color: SURFACE_COLORS.textSecondary, marginBottom: '4px' }}>
          <span>Syndicate Confidence</span>
          <span style={{ fontWeight: 700, color: isTopLead ? RISK_SCALE.medium : STATUS_COLORS.confidenceBar }}>
            {confRounded}%
          </span>
        </div>
        <div style={{ width: '100%', height: '6px', backgroundColor: SURFACE_COLORS.borderSubtle, borderRadius: '3px', overflow: 'hidden' }}>
          <div
            style={{
              width: `${Math.min(100, Math.max(5, confRounded))}%`,
              height: '100%',
              backgroundColor: isTopLead ? RISK_SCALE.medium : STATUS_COLORS.confidenceBar,
              borderRadius: '3px',
              transition: 'width 0.4s ease'
            }}
          />
        </div>
      </div>

      {/* Description */}
      {description && (
        <p style={{ fontSize: '0.76rem', color: SURFACE_COLORS.textSecondary, lineHeight: 1.4, margin: '0 0 8px 0' }}>
          {description}
        </p>
      )}

      {/* Case ID Chips */}
      <div style={{ display: 'flex', flexWrap: 'wrap', gap: '4px', marginBottom: '8px' }}>
        {case_ids.map((cid) => (
          <span
            key={cid}
            className={`badge ${cid.startsWith('CYBER') ? 'badge-rose' : 'badge-emerald'}`}
            style={{ fontSize: '0.68rem', fontFamily: 'var(--font-mono)' }}
          >
            {cid}
          </span>
        ))}
      </div>

      {/* Shared Evidence Bullets */}
      {evidence && evidence.length > 0 && (
        <div style={{ borderTop: `1px solid ${SURFACE_COLORS.borderSubtle}`, paddingTop: '8px' }}>
          <div style={{ fontSize: '0.70rem', fontWeight: 600, color: SURFACE_COLORS.textSecondary, marginBottom: '4px' }}>
            Shared Evidence Artifacts:
          </div>
          <ul style={{ listStyle: 'none', paddingLeft: 0, margin: 0, display: 'flex', flexDirection: 'column', gap: '4px' }}>
            {evidence.slice(0, 3).map((ev, idx) => (
              <li
                key={idx}
                style={{
                  fontSize: '0.72rem',
                  color: SURFACE_COLORS.textSecondary,
                  lineHeight: 1.35,
                  display: 'flex',
                  gap: '6px'
                }}
              >
                <span style={{ color: isTopLead ? RISK_SCALE.medium : STATUS_COLORS.confidenceBar, fontWeight: 700 }}>✓</span>
                <span>{ev}</span>
              </li>
            ))}
          </ul>
        </div>
      )}

      <div style={{ marginTop: '10px', display: 'flex', justifyContent: 'flex-end' }}>
        <button
          className="btn-secondary"
          onClick={(e) => {
            e.stopPropagation();
            handleClick();
          }}
          style={{
            fontSize: '0.72rem',
            padding: '4px 8px',
            borderColor: isSelected ? STATUS_COLORS.confidenceBar : SURFACE_COLORS.border
          }}
        >
          {isSelected ? 'Cluster Highlighted in Graph' : 'Highlight Cluster in Graph →'}
        </button>
      </div>
    </div>
  );
}
