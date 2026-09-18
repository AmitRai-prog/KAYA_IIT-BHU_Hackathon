import React from 'react';
import {
  SURFACE_COLORS,
  RISK_SCALE,
  SUB_SCORE_COLORS,
  getRiskLevel
} from '../theme/tokens';

export default function ScoreCard({
  title = 'Score Assessment',
  score = null,
  subScores = null,
  items = [],
  itemsTitle = 'Key Factors & Evidence',
  loading = false,
  error = null,
  badge = null
}) {
  if (loading) {
    return (
      <div className="ui-card shimmer-loading" style={{ height: '180px' }}>
        <div style={{ height: '20px', width: '40%', marginBottom: '12px' }} className="shimmer-loading" />
        <div style={{ height: '40px', width: '80%', marginBottom: '12px' }} className="shimmer-loading" />
        <div style={{ height: '60px', width: '100%' }} className="shimmer-loading" />
      </div>
    );
  }

  if (error) {
    return (
      <div className="ui-card" style={{ borderColor: RISK_SCALE.highBorder }}>
        <div style={{ fontSize: '0.85rem', fontWeight: 600, color: RISK_SCALE.high }}>{title}</div>
        <div style={{ fontSize: '0.8rem', color: RISK_SCALE.high, marginTop: '6px' }}>{error}</div>
      </div>
    );
  }

  const hasScore = score !== null && score !== undefined && typeof score === 'number';
  const numericScore = hasScore ? Math.round(score * 10) / 10 : 0;
  const riskInfo = getRiskLevel(numericScore);

  let scoreColor = hasScore ? riskInfo.color : SURFACE_COLORS.textMuted;
  let bandLabel = hasScore ? `${riskInfo.level} Risk` : 'Unrated';

  // Circular gauge calculations
  const radius = 32;
  const circumference = 2 * Math.PI * radius;
  const strokeDashoffset = hasScore ? circumference - (numericScore / 100) * circumference : circumference;

  return (
    <div className="ui-card" id={`score-card-${title.toLowerCase().replace(/\s+/g, '-')}`}>
      {/* Header */}
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '12px' }}>
        <span style={{ fontSize: '0.84rem', fontWeight: 700, color: SURFACE_COLORS.textPrimary, letterSpacing: '0.01em' }}>
          {title}
        </span>
        {badge && <span className="badge badge-amber">{badge}</span>}
      </div>

      {/* Gauge and Band */}
      <div style={{ display: 'flex', alignItems: 'center', gap: '16px', marginBottom: '14px' }}>
        {/* Radial SVG Gauge */}
        <div style={{ position: 'relative', width: '74px', height: '74px', flexShrink: 0 }}>
          <svg width="74" height="74" style={{ transform: 'rotate(-90deg)' }}>
            <circle
              cx="37"
              cy="37"
              r={radius}
              stroke={SURFACE_COLORS.borderSubtle}
              strokeWidth="7"
              fill="transparent"
            />
            {hasScore && (
              <circle
                cx="37"
                cy="37"
                r={radius}
                stroke={scoreColor}
                strokeWidth="7"
                strokeDasharray={circumference}
                strokeDashoffset={strokeDashoffset}
                strokeLinecap="round"
                fill="transparent"
                style={{ transition: 'stroke-dashoffset 0.6s ease' }}
              />
            )}
          </svg>
          <div
            style={{
              position: 'absolute',
              inset: 0,
              display: 'flex',
              flexDirection: 'column',
              alignItems: 'center',
              justifyContent: 'center',
              textAlign: 'center'
            }}
          >
            {hasScore ? (
              <>
                <span style={{ fontSize: '1.05rem', fontWeight: 800, color: SURFACE_COLORS.textPrimary, lineHeight: 1 }}>
                  {numericScore}
                </span>
                <span style={{ fontSize: '0.62rem', color: SURFACE_COLORS.textMuted }}>/100</span>
              </>
            ) : (
              <span style={{ fontSize: '0.68rem', color: SURFACE_COLORS.textMuted, padding: '0 4px', lineHeight: 1.1 }}>
                Not Scored
              </span>
            )}
          </div>
        </div>

        {/* Rating summary */}
        <div style={{ display: 'flex', flexDirection: 'column', gap: '3px' }}>
          <div style={{ fontSize: '0.74rem', color: SURFACE_COLORS.textSecondary }}>Classification:</div>
          <div style={{ fontSize: '0.90rem', fontWeight: 700, color: scoreColor }}>
            {hasScore ? bandLabel : 'Not yet scored'}
          </div>
          <div style={{ fontSize: '0.70rem', color: SURFACE_COLORS.textMuted }}>
            {hasScore ? 'Statistical network & behavioral telemetry' : 'Baseline entity with zero adverse activity'}
          </div>
        </div>
      </div>

      {/* Optional Sub-scores Grid */}
      {subScores && (
        <div
          style={{
            display: 'grid',
            gridTemplateColumns: 'repeat(2, 1fr)',
            gap: '6px',
            marginBottom: '14px',
            background: SURFACE_COLORS.appBg,
            padding: '8px',
            borderRadius: 'var(--radius-sm)',
            border: `1px solid ${SURFACE_COLORS.border}`
          }}
        >
          {subScores.network !== undefined && (
            <div>
              <div style={{ fontSize: '0.68rem', color: SURFACE_COLORS.textSecondary }}>Network Influence</div>
              <div style={{ fontSize: '0.84rem', fontWeight: 700, color: SUB_SCORE_COLORS.network }}>
                {Math.round(subScores.network * 10) / 10}
              </div>
            </div>
          )}
          {subScores.transaction !== undefined && (
            <div>
              <div style={{ fontSize: '0.68rem', color: SURFACE_COLORS.textSecondary }}>Transaction Anomaly</div>
              <div style={{ fontSize: '0.84rem', fontWeight: 700, color: SUB_SCORE_COLORS.transaction }}>
                {Math.round(subScores.transaction * 10) / 10}
              </div>
            </div>
          )}
          {subScores.mo !== undefined && (
            <div>
              <div style={{ fontSize: '0.68rem', color: SURFACE_COLORS.textSecondary }}>MO Pattern Linkage</div>
              <div style={{ fontSize: '0.84rem', fontWeight: 700, color: SUB_SCORE_COLORS.mo }}>
                {Math.round(subScores.mo * 10) / 10}
              </div>
            </div>
          )}
          {subScores.behavior !== undefined && (
            <div>
              <div style={{ fontSize: '0.68rem', color: SURFACE_COLORS.textSecondary }}>Behavior Anomaly</div>
              <div style={{ fontSize: '0.84rem', fontWeight: 700, color: SUB_SCORE_COLORS.behavior }}>
                {Math.round(subScores.behavior * 10) / 10}
              </div>
            </div>
          )}
        </div>
      )}

      {/* Evidence & Factors List */}
      {items && items.length > 0 && (
        <div>
          <div style={{ fontSize: '0.74rem', fontWeight: 600, color: SURFACE_COLORS.textSecondary, marginBottom: '6px' }}>
            {itemsTitle}
          </div>
          <ul style={{ listStyle: 'none', paddingLeft: 0, margin: 0, display: 'flex', flexDirection: 'column', gap: '6px' }}>
            {items.map((item, idx) => (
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
                <span style={{ color: scoreColor, marginTop: '2px' }}>▸</span>
                <span>{item}</span>
              </li>
            ))}
          </ul>
        </div>
      )}
    </div>
  );
}
