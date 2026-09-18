/**
 * Design Tokens & Theme Configuration
 * AI-Powered Criminal Network Analysis System
 * Single Source of Truth for Light Theme Design System
 */

export const SURFACE_COLORS = {
  appBg: '#f8fafc',             // Light neutral grey/off-white
  cardBg: '#ffffff',            // Pure white card/panel
  sidebarBg: '#ffffff',         // White sidebar
  topBarBg: '#ffffff',          // White top-bar
  activeNavBg: '#0f172a',       // Dark navy/near-black background for active item
  activeNavText: '#ffffff',     // White text for active nav
  textPrimary: '#0f172a',       // Dark slate/near-black
  textSecondary: '#64748b',     // Medium grey
  textMuted: '#94a3b8',         // Light grey
  border: '#e2e8f0',            // Light grey divider/border
  borderSubtle: '#f1f5f9',      // Very light border
  borderHighlight: '#cbd5e1',   // Accentuated border
  shadowCard: '0 1px 3px 0 rgba(0, 0, 0, 0.07), 0 1px 2px -1px rgba(0, 0, 0, 0.05)',
  shadowElevated: '0 10px 15px -3px rgba(0, 0, 0, 0.08), 0 4px 6px -4px rgba(0, 0, 0, 0.04)'
};

export const NODE_COLORS = {
  Person: '#1e293b',            // Dark slate/near-black
  Case: '#10b981',              // Green
  Phone: '#f97316',             // Orange
  UPI: '#8b5cf6',               // Purple
  Vehicle: '#64748b',           // Light grey
  Location: '#475569',          // Slate grey
  Default: '#64748b'            // Neutral grey
};

export const NODE_SHAPES = {
  Person: 'ellipse',
  Case: 'round-rectangle',
  Phone: 'diamond',
  UPI: 'hexagon',
  Vehicle: 'round-tag',
  Location: 'star',
  Default: 'ellipse'
};

export const EDGE_COLORS = {
  direct: '#94a3b8',            // Neutral grey, solid line
  mo: '#64748b',                // Neutral grey, dashed line
  crossDomain: '#8b5cf6',       // Violet/cyan, visually distinct glow
  highlight: '#0284c7'          // Selection highlight
};

export const RISK_SCALE = {
  highThreshold: 70,
  mediumThreshold: 35,
  high: '#ef4444',              // Red
  highBg: 'rgba(239, 68, 68, 0.08)',
  highBorder: 'rgba(239, 68, 68, 0.25)',
  medium: '#f59e0b',            // Amber/orange
  mediumBg: 'rgba(245, 158, 11, 0.08)',
  mediumBorder: 'rgba(245, 158, 11, 0.25)',
  low: '#10b981',               // Green
  lowBg: 'rgba(16, 185, 129, 0.08)',
  lowBorder: 'rgba(16, 185, 129, 0.25)'
};

export const SUB_SCORE_COLORS = {
  network: '#1e3a8a',           // Navy
  transaction: '#7c3aed',       // Purple
  mo: '#ea580c',                // Orange
  behavior: '#b45309'           // Amber-brown
};

export const STATUS_COLORS = {
  online: '#22c55e',            // Green dot
  offline: '#ef4444',           // Red dot
  confidenceBar: '#2563eb',     // Blue
  primaryBtnBg: '#0f172a',      // Dark navy/near-black fill
  primaryBtnText: '#ffffff',    // White text
  primaryBtnHover: '#1e293b',   // Slightly lighter navy
  secondaryBtnBg: '#ffffff',    // White background
  secondaryBtnBorder: '#0f172a',// Dark border/outline
  secondaryBtnText: '#0f172a',  // Dark text
  secondaryBtnHover: '#f8fafc'  // Off-white hover
};

/**
 * Returns unified risk level badge styling and label.
 * Single source of truth for all risk thresholds in the application.
 */
export function getRiskLevel(score) {
  const num = Number(score) || 0;
  if (num >= RISK_SCALE.highThreshold) {
    return {
      level: 'High',
      color: RISK_SCALE.high,
      bg: RISK_SCALE.highBg,
      border: RISK_SCALE.highBorder,
      numeric: num
    };
  }
  if (num >= RISK_SCALE.mediumThreshold) {
    return {
      level: 'Medium',
      color: RISK_SCALE.medium,
      bg: RISK_SCALE.mediumBg,
      border: RISK_SCALE.mediumBorder,
      numeric: num
    };
  }
  return {
    level: 'Low',
    color: RISK_SCALE.low,
    bg: RISK_SCALE.lowBg,
    border: RISK_SCALE.lowBorder,
    numeric: num
  };
}

/**
 * Returns severity level badge styling and label for cases based on risk or financial loss.
 */
export function getSeverityLevel(caseObjOrLoss) {
  let score = 0;
  if (typeof caseObjOrLoss === 'number') {
    score = caseObjOrLoss >= 100000 ? 80 : caseObjOrLoss >= 25000 ? 50 : 20;
  } else if (caseObjOrLoss && typeof caseObjOrLoss === 'object') {
    const loss = Number(caseObjOrLoss.loss_amount || caseObjOrLoss.loss || 0);
    const risk = Number(caseObjOrLoss.risk_score || 0);
    if (risk > 0) {
      return getRiskLevel(risk);
    }
    score = loss >= 100000 ? 80 : loss >= 25000 ? 50 : 20;
  }
  return getRiskLevel(score);
}

/**
 * Node color lookup matching GraphView, legend, and inspector.
 */
export function getNodeColor(type) {
  return NODE_COLORS[type] || NODE_COLORS.Default;
}

/**
 * Node icon lookup.
 */
export function getNodeIcon(type) {
  switch (type) {
    case 'Person': return '👤';
    case 'Case': return '📁';
    case 'Phone': return '📱';
    case 'UPI': return '💳';
    case 'Vehicle': return '🚗';
    case 'Location': return '📍';
    default: return '⚪';
  }
}
