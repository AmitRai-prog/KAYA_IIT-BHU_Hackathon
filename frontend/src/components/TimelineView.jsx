import React, { useEffect, useState } from 'react';
import { getTimeline } from '../api/apiClient';
import {
  SURFACE_COLORS,
  STATUS_COLORS,
  RISK_SCALE
} from '../theme/tokens';

export default function TimelineView({ caseId = 'FIR-2024-VNS-0012', onSelectEntity }) {
  const [timeline, setTimeline] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  useEffect(() => {
    if (!caseId) return;

    let isMounted = true;
    setLoading(true);
    setError(null);

    getTimeline(caseId)
      .then((data) => {
        if (!isMounted) return;
        setTimeline(Array.isArray(data) ? data : []);
      })
      .catch((err) => {
        if (!isMounted) return;
        console.error(`Failed to fetch timeline for ${caseId}:`, err);
        setError(err.response?.data?.detail || err.message || 'Failed to load timeline.');
      })
      .finally(() => {
        if (isMounted) setLoading(false);
      });

    return () => {
      isMounted = false;
    };
  }, [caseId]);

  const formatDateTime = (isoString) => {
    if (!isoString) return 'Timestamp unavailable';
    try {
      const d = new Date(isoString);
      return d.toLocaleString('en-US', {
        month: 'short',
        day: 'numeric',
        year: 'numeric',
        hour: '2-digit',
        minute: '2-digit',
        second: '2-digit',
        hour12: false
      });
    } catch {
      return isoString;
    }
  };

  const getEventBadgeClass = (type = '') => {
    const t = type.toLowerCase();
    if (t.includes('transfer') || t.includes('payment') || t.includes('upi') || t.includes('extortion')) {
      return 'badge-amber';
    }
    if (t.includes('armed') || t.includes('weapon') || t.includes('incident') || t.includes('robbery')) {
      return 'badge-rose';
    }
    if (t.includes('call') || t.includes('phone') || t.includes('reconnaissance') || t.includes('cctv')) {
      return 'badge-blue';
    }
    return 'badge-emerald';
  };

  return (
    <div id="timeline-view-container" style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
      {/* Header */}
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
        <div>
          <div style={{ fontSize: '0.72rem', color: SURFACE_COLORS.textSecondary, textTransform: 'uppercase', letterSpacing: '0.04em' }}>
            Event Chronology
          </div>
          <div style={{ fontSize: '1rem', fontWeight: 800, color: SURFACE_COLORS.textPrimary, fontFamily: 'var(--font-mono)' }}>
            {caseId || 'No Case Selected'}
          </div>
        </div>
        {caseId && (
          <span className={`badge ${caseId.startsWith('CYBER') ? 'badge-rose' : 'badge-emerald'}`}>
            {caseId.startsWith('CYBER') ? 'Cyber Complaint' : 'Physical FIR'}
          </span>
        )}
      </div>

      {/* Loading Skeleton */}
      {loading && (
        <div style={{ display: 'flex', flexDirection: 'column', gap: '10px' }}>
          <div className="shimmer-loading" style={{ height: '40px', width: '100%' }} />
          <div className="shimmer-loading" style={{ height: '70px', width: '100%' }} />
          <div className="shimmer-loading" style={{ height: '70px', width: '100%' }} />
        </div>
      )}

      {/* Error Callout */}
      {error && !loading && (
        <div className="error-callout">
          <div style={{ fontWeight: 600 }}>Timeline Retrieval Error</div>
          <div>{error}</div>
        </div>
      )}

      {/* Empty State */}
      {!loading && !error && timeline.length === 0 && (
        <div className="ui-card" style={{ textAlign: 'center', padding: '24px 12px', color: SURFACE_COLORS.textMuted }}>
          <div style={{ fontSize: '0.88rem', fontWeight: 600, color: SURFACE_COLORS.textPrimary, marginBottom: '4px' }}>
            Single-Point Incident
          </div>
          <div style={{ fontSize: '0.76rem' }}>
            This case does not have serialized sub-events logged. The FIR was registered at its primary filing timestamp.
          </div>
        </div>
      )}

      {/* Vertical Timeline Track */}
      {!loading && !error && timeline.length > 0 && (
        <div style={{ position: 'relative', paddingLeft: '22px' }}>
          {/* Vertical line */}
          <div
            style={{
              position: 'absolute',
              top: '8px',
              bottom: '8px',
              left: '6px',
              width: '2px',
              backgroundColor: SURFACE_COLORS.borderHighlight
            }}
          />

          <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
            {timeline.map((evt, idx) => (
              <div key={idx} style={{ position: 'relative' }}>
                {/* Timeline node dot */}
                <div
                  style={{
                    position: 'absolute',
                    left: '-20px',
                    top: '6px',
                    width: '10px',
                    height: '10px',
                    borderRadius: '50%',
                    backgroundColor: STATUS_COLORS.confidenceBar,
                    border: `2px solid ${SURFACE_COLORS.cardBg}`,
                    boxShadow: `0 0 0 1px ${SURFACE_COLORS.borderHighlight}`
                  }}
                />

                {/* Event Card */}
                <div
                  className="ui-card"
                  style={{
                    padding: '10px 12px',
                    borderLeft: `3px solid ${STATUS_COLORS.confidenceBar}`
                  }}
                >
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '6px', flexWrap: 'wrap', gap: '4px' }}>
                    <span className={`badge ${getEventBadgeClass(evt.event_type)}`}>
                      {evt.event_type || 'Incident Event'}
                    </span>
                    <span style={{ fontSize: '0.70rem', color: SURFACE_COLORS.textSecondary, fontFamily: 'var(--font-mono)' }}>
                      {formatDateTime(evt.timestamp)}
                    </span>
                  </div>

                  <p style={{ fontSize: '0.78rem', color: SURFACE_COLORS.textPrimary, lineHeight: 1.45, margin: 0 }}>
                    {evt.description}
                  </p>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
