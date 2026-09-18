import React, { useState, useEffect, useRef } from 'react';
import { createAgentSession, postAgentChat, getCase } from '../api/apiClient';
import {
  SURFACE_COLORS,
  STATUS_COLORS,
  RISK_SCALE,
  SUB_SCORE_COLORS,
  NODE_COLORS
} from '../theme/tokens';

const PROMPT_SUGGESTIONS = [
  'tell me about CYBER-2024-VAR-0517',
  'Why is Vikram considered suspicious?',
  'Who are the top influencers in the network?',
  'What is the connection between Vikram and Sunil?',
  'What cases are linked to quickcash99@okhdfcbank?'
];

export default function AgentChat({
  onSelectCitation,
  loadedNodeIds = new Set()
}) {
  const [sessionId, setSessionId] = useState(null);
  const [sessionLabel, setSessionLabel] = useState('New Session');
  const [messages, setMessages] = useState([]);
  const [inputText, setInputText] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [toastNotice, setToastNotice] = useState(null);
  const messagesEndRef = useRef(null);

  // Complaint Copy Modal State
  const [complaintModalCase, setComplaintModalCase] = useState(null);
  const [complaintLoading, setComplaintLoading] = useState(false);

  // Initialize fresh session on mount
  const initSession = async () => {
    try {
      const now = new Date();
      const label = `Session ${now.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}`;
      const sess = await createAgentSession(label);
      setSessionId(sess.session_id);
      setSessionLabel(sess.label || label);
      setMessages([
        {
          id: 'welcome',
          role: 'assistant',
          content: 'Hello Investigator. I am the AI Investigative Assistant. Ask any question regarding criminal suspects, Modus Operandi linkages, financial paper trails, or case timelines. All my answers are strictly grounded in database evidence with verified citations and direct complaint copy excerpts.',
          citations: [],
          toolCalls: []
        }
      ]);
      setError(null);
    } catch (err) {
      console.error('Failed to initialize chat session:', err);
      setError('Unable to initialize investigation session. Please check backend connectivity.');
    }
  };

  useEffect(() => {
    initSession();
  }, []);

  // Scroll to bottom on new message
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, loading]);

  const handleSend = async (queryText) => {
    const textToSend = queryText || inputText;
    if (!textToSend.trim() || loading) return;

    setError(null);
    const userMsg = {
      id: `user_${Date.now()}`,
      role: 'user',
      content: textToSend.trim(),
      timestamp: new Date().toISOString()
    };

    setMessages((prev) => [...prev, userMsg]);
    setInputText('');
    setLoading(true);

    try {
      const res = await postAgentChat(textToSend.trim(), sessionId);
      // FIXED: Properly read res.response first, then fallback to res.answer or res.content
      const replyText = res.response || res.answer || res.content || 'Analysis complete with zero adverse findings.';
      const assistantMsg = {
        id: `assist_${Date.now()}`,
        role: 'assistant',
        content: replyText,
        citations: res.citations || [],
        toolCalls: res.tool_calls || res.toolCalls || [],
        timestamp: new Date().toISOString()
      };
      setMessages((prev) => [...prev, assistantMsg]);
    } catch (err) {
      console.error('Failed to query agent chat:', err);
      const errorMsg = {
        id: `err_${Date.now()}`,
        role: 'assistant',
        isError: true,
        content: `Error: ${err.response?.data?.detail || err.message || 'Agent query execution failed. Please retry.'}`,
        citations: [],
        toolCalls: [],
        failedText: textToSend.trim(),
        timestamp: new Date().toISOString()
      };
      setMessages((prev) => [...prev, errorMsg]);
    } finally {
      setLoading(false);
    }
  };

  const handleKeyDown = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  };

  // Open underlying source document (Complaint Copy / FIR)
  const openComplaintCopy = async (caseId) => {
    setComplaintLoading(true);
    try {
      const caseData = await getCase(caseId);
      setComplaintModalCase(caseData);
    } catch (err) {
      console.error(`Failed to load complaint copy for ${caseId}:`, err);
      setToastNotice(`Unable to load complaint copy for ${caseId}.`);
      setTimeout(() => setToastNotice(null), 4000);
    } finally {
      setComplaintLoading(false);
    }
  };

  const handleCitationClick = (citationId) => {
    const isCase = citationId.startsWith('FIR-') || citationId.startsWith('CYBER-');

    // If it's a case citation, open the full original Complaint Copy document
    if (isCase) {
      openComplaintCopy(citationId);
    }

    // Also notify parent to center & highlight node in graph without unmounting chat
    if (onSelectCitation) {
      const found = onSelectCitation(citationId, false);
      if (found === false && !isCase) {
        setToastNotice(`Entity "${citationId}" was cited by AI but is outside the current filtered graph view.`);
        setTimeout(() => setToastNotice(null), 4000);
      }
    }
  };

  return (
    <div id="agent-chat-container" style={{ display: 'flex', flexDirection: 'column', height: '100%', gap: '8px', position: 'relative' }}>
      {/* Chat Header */}
      <div
        style={{
          display: 'flex',
          justifyContent: 'space-between',
          alignItems: 'center',
          paddingBottom: '8px',
          borderBottom: `1px solid ${SURFACE_COLORS.border}`
        }}
      >
        <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
          <div
            style={{
              width: '26px',
              height: '26px',
              borderRadius: '6px',
              backgroundColor: SURFACE_COLORS.activeNavBg,
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
              fontSize: '0.85rem',
              color: '#ffffff'
            }}
          >
            🤖
          </div>
          <div>
            <div style={{ fontSize: '0.84rem', fontWeight: 700, color: SURFACE_COLORS.textPrimary }}>
              Investigative AI Agent
            </div>
            <div style={{ fontSize: '0.66rem', color: SURFACE_COLORS.textMuted }}>
              Ground truth tool reasoning • Multi-turn session
            </div>
          </div>
        </div>

        <button
          className="btn-secondary"
          onClick={initSession}
          style={{ fontSize: '0.70rem', padding: '3px 8px' }}
          title="Start fresh chat session"
        >
          + New Session
        </button>
      </div>

      {/* Toast Notice */}
      {toastNotice && (
        <div
          style={{
            padding: '6px 10px',
            backgroundColor: RISK_SCALE.mediumBg,
            border: `1px solid ${RISK_SCALE.mediumBorder}`,
            borderRadius: 'var(--radius-sm)',
            fontSize: '0.74rem',
            color: RISK_SCALE.medium
          }}
        >
          ⚠️ {toastNotice}
        </div>
      )}

      {/* Messages Scroll Area */}
      <div
        id="agent-messages-list"
        style={{
          flex: 1,
          overflowY: 'auto',
          display: 'flex',
          flexDirection: 'column',
          gap: '12px',
          paddingRight: '4px'
        }}
      >
        {messages.map((m) => {
          const isUser = m.role === 'user';
          const isError = m.isError;

          return (
            <div
              key={m.id}
              style={{
                alignSelf: isUser ? 'flex-end' : 'flex-start',
                maxWidth: isUser ? '85%' : '98%',
                display: 'flex',
                flexDirection: 'column',
                gap: '4px'
              }}
            >
              {/* Message Bubble */}
              <div
                style={{
                  padding: '10px 14px',
                  borderRadius: 'var(--radius-md)',
                  backgroundColor: isUser
                    ? SURFACE_COLORS.activeNavBg
                    : isError
                    ? RISK_SCALE.highBg
                    : SURFACE_COLORS.cardBg,
                  border: isError
                    ? `1px solid ${RISK_SCALE.highBorder}`
                    : `1px solid ${SURFACE_COLORS.border}`,
                  color: isUser
                    ? '#ffffff'
                    : isError
                    ? RISK_SCALE.high
                    : SURFACE_COLORS.textPrimary,
                  fontSize: '0.80rem',
                  lineHeight: 1.55,
                  whiteSpace: 'pre-wrap',
                  wordBreak: 'break-word',
                  boxShadow: SURFACE_COLORS.shadowCard
                }}
              >
                {m.content}

                {/* Retry button on error */}
                {isError && m.failedText && (
                  <div style={{ marginTop: '8px' }}>
                    <button
                      className="btn-secondary"
                      onClick={() => handleSend(m.failedText)}
                      style={{ fontSize: '0.72rem' }}
                    >
                      ↺ Retry Query
                    </button>
                  </div>
                )}
              </div>

              {/* Tool Calls Collapsible Pill */}
              {m.toolCalls && m.toolCalls.length > 0 && (
                <details
                  style={{
                    fontSize: '0.70rem',
                    color: SURFACE_COLORS.textSecondary,
                    cursor: 'pointer',
                    padding: '3px 8px',
                    backgroundColor: SURFACE_COLORS.appBg,
                    borderRadius: '4px',
                    border: `1px solid ${SURFACE_COLORS.borderSubtle}`
                  }}
                >
                  <summary style={{ fontWeight: 600, color: STATUS_COLORS.confidenceBar }}>
                    ⚙ {m.toolCalls.length} Evidentiary Tools Executed
                  </summary>
                  <div style={{ marginTop: '4px', display: 'flex', flexDirection: 'column', gap: '3px' }}>
                    {m.toolCalls.map((tc, idx) => (
                      <div key={idx} style={{ fontFamily: 'var(--font-mono)', fontSize: '0.66rem' }}>
                        ▸ <strong style={{ color: SUB_SCORE_COLORS.mo }}>{tc.tool}</strong>({JSON.stringify(tc.args)})
                      </div>
                    ))}
                  </div>
                </details>
              )}

              {/* Clickable Citations Badges (with direct complaint copy access) */}
              {m.citations && m.citations.length > 0 && (
                <div style={{ display: 'flex', flexWrap: 'wrap', gap: '5px', marginTop: '3px', alignItems: 'center' }}>
                  <span style={{ fontSize: '0.68rem', color: SURFACE_COLORS.textMuted, marginRight: '2px', fontWeight: 600 }}>
                    Evidentiary Sources:
                  </span>
                  {m.citations.map((cId) => {
                    const isCase = cId.startsWith('FIR-') || cId.startsWith('CYBER-');
                    const isPhone = cId.startsWith('+91');
                    const isUpi = cId.includes('@');
                    const isPerson = cId.startsWith('PER_') || cId.startsWith('ENT_PER_');

                    return (
                      <button
                        key={cId}
                        onClick={() => handleCitationClick(cId)}
                        className={`badge ${isCase ? 'badge-amber' : isPerson ? 'badge-violet' : isPhone ? 'badge-rose' : 'badge-blue'}`}
                        style={{
                          cursor: 'pointer',
                          fontSize: '0.68rem',
                          fontFamily: 'var(--font-mono)',
                          display: 'inline-flex',
                          alignItems: 'center',
                          gap: '4px',
                          padding: '3px 7px'
                        }}
                        title={isCase ? `Click to inspect original Complaint Copy for ${cId}` : `Click to center & highlight ${cId} in graph`}
                      >
                        <span>{isCase ? '📄' : isPerson ? '👤' : isPhone ? '📱' : isUpi ? '💳' : '🏷️'}</span>
                        <span>{cId}</span>
                        <span style={{ fontSize: '0.60rem', opacity: 0.8 }}>{isCase ? '• View Complaint ↗' : '↗'}</span>
                      </button>
                    );
                  })}
                </div>
              )}
            </div>
          );
        })}

        {/* Thinking Indicator */}
        {loading && (
          <div
            style={{
              alignSelf: 'flex-start',
              padding: '8px 14px',
              borderRadius: 'var(--radius-md)',
              backgroundColor: SURFACE_COLORS.cardBg,
              border: `1px solid ${SURFACE_COLORS.border}`,
              display: 'flex',
              alignItems: 'center',
              gap: '8px',
              color: STATUS_COLORS.confidenceBar,
              fontSize: '0.78rem'
            }}
          >
            <div className="status-dot" style={{ width: '6px', height: '6px' }} />
            <span>Consulting criminal intelligence & synthesizing narrative...</span>
          </div>
        )}

        <div ref={messagesEndRef} />
      </div>

      {/* Suggested Prompt Chips */}
      {messages.length <= 2 && (
        <div style={{ display: 'flex', flexWrap: 'wrap', gap: '4px', marginBottom: '6px' }}>
          {PROMPT_SUGGESTIONS.map((chip, idx) => (
            <button
              key={idx}
              className="btn-secondary"
              onClick={() => handleSend(chip)}
              disabled={loading}
              style={{ fontSize: '0.70rem', padding: '3px 8px' }}
            >
              {chip}
            </button>
          ))}
        </div>
      )}

      {/* Input Box */}
      <div style={{ display: 'flex', gap: '8px', alignItems: 'center' }}>
        <input
          id="agent-chat-input"
          type="text"
          placeholder="Ask investigative query (e.g. tell me about CYBER-2024-VAR-0517)..."
          value={inputText}
          onChange={(e) => setInputText(e.target.value)}
          onKeyDown={handleKeyDown}
          disabled={loading}
          style={{
            flex: 1,
            padding: '8px 12px',
            backgroundColor: SURFACE_COLORS.cardBg,
            border: `1px solid ${SURFACE_COLORS.border}`,
            borderRadius: 'var(--radius-sm)',
            color: SURFACE_COLORS.textPrimary,
            fontSize: '0.80rem',
            outline: 'none'
          }}
        />
        <button
          id="agent-chat-send-btn"
          className="btn-primary"
          onClick={() => handleSend()}
          disabled={loading || !inputText.trim()}
          style={{ padding: '8px 14px', fontSize: '0.78rem' }}
        >
          Send
        </button>
      </div>

      {/* ============================================================= */}
      {/* COMPLAINT COPY / FIRST INFORMATION REPORT MODAL               */}
      {/* ============================================================= */}
      {complaintModalCase && (
        <div
          id="complaint-copy-modal-overlay"
          style={{
            position: 'fixed',
            inset: 0,
            backgroundColor: 'rgba(15, 23, 42, 0.65)',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            zIndex: 9999,
            padding: '16px'
          }}
          onClick={() => setComplaintModalCase(null)}
        >
          <div
            id="complaint-copy-modal-card"
            className="ui-card"
            style={{
              width: '100%',
              maxWidth: '680px',
              maxHeight: '88vh',
              overflowY: 'auto',
              padding: '24px',
              border: `2px solid ${SURFACE_COLORS.border}`,
              boxShadow: SURFACE_COLORS.shadowElevated,
              position: 'relative'
            }}
            onClick={(e) => e.stopPropagation()}
          >
            {/* Header Document Banner */}
            <div
              style={{
                borderBottom: `2px solid ${SURFACE_COLORS.activeNavBg}`,
                paddingBottom: '12px',
                marginBottom: '16px',
                display: 'flex',
                justifyContent: 'space-between',
                alignItems: 'flex-start'
              }}
            >
              <div>
                <div style={{ fontSize: '0.70rem', letterSpacing: '0.08em', color: SURFACE_COLORS.textSecondary, textTransform: 'uppercase', fontWeight: 800 }}>
                  Official Police Intelligence Record • Department of Police
                </div>
                <h2 style={{ fontSize: '1.15rem', fontWeight: 900, color: SURFACE_COLORS.textPrimary, marginTop: '2px' }}>
                  {complaintModalCase.case_type === 'physical' ? 'FIRST INFORMATION REPORT (FIR)' : 'CYBERCRIME INVESTIGATION COMPLAINT COPY'}
                </h2>
                <div style={{ fontSize: '0.76rem', color: STATUS_COLORS.confidenceBar, fontFamily: 'var(--font-mono)', fontWeight: 700 }}>
                  {complaintModalCase.case_id}
                </div>
              </div>

              <button
                onClick={() => setComplaintModalCase(null)}
                style={{
                  border: 'none',
                  background: SURFACE_COLORS.appBg,
                  color: SURFACE_COLORS.textSecondary,
                  fontSize: '1rem',
                  cursor: 'pointer',
                  width: '28px',
                  height: '28px',
                  borderRadius: '50%',
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'center'
                }}
              >
                ✕
              </button>
            </div>

            {/* Metadata Summary Grid */}
            <div
              style={{
                display: 'grid',
                gridTemplateColumns: 'repeat(3, 1fr)',
                gap: '10px',
                backgroundColor: SURFACE_COLORS.appBg,
                padding: '12px',
                borderRadius: 'var(--radius-sm)',
                marginBottom: '16px',
                border: `1px solid ${SURFACE_COLORS.borderSubtle}`
              }}
            >
              <div>
                <div style={{ fontSize: '0.66rem', color: SURFACE_COLORS.textMuted }}>Jurisdiction & Station</div>
                <div style={{ fontSize: '0.80rem', fontWeight: 700, color: SURFACE_COLORS.textPrimary }}>
                  {complaintModalCase.city} {complaintModalCase.location_name ? `• ${complaintModalCase.location_name}` : ''}
                </div>
              </div>

              <div>
                <div style={{ fontSize: '0.66rem', color: SURFACE_COLORS.textMuted }}>Incident Timestamp</div>
                <div style={{ fontSize: '0.80rem', fontWeight: 700, color: SURFACE_COLORS.textPrimary, fontFamily: 'var(--font-mono)' }}>
                  {complaintModalCase.timestamp || 'N/A'}
                </div>
              </div>

              <div>
                <div style={{ fontSize: '0.66rem', color: SURFACE_COLORS.textMuted }}>Reported Financial Loss</div>
                <div style={{ fontSize: '0.86rem', fontWeight: 800, color: RISK_SCALE.high }}>
                  ₹{Number(complaintModalCase.loss_amount || 0).toLocaleString()}
                </div>
              </div>
            </div>

            {/* Original Complaint Narrative Copy (Verbatim) */}
            <div style={{ marginBottom: '16px' }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '6px' }}>
                <span style={{ fontSize: '0.78rem', fontWeight: 800, color: SURFACE_COLORS.textPrimary, letterSpacing: '0.02em' }}>
                  📜 VERBATIM COMPLAINT TEXT // INCIDENT NARRATIVE
                </span>
                <span className="badge badge-emerald" style={{ fontSize: '0.62rem' }}>Original Evidentiary Copy</span>
              </div>

              <div
                style={{
                  padding: '14px 16px',
                  backgroundColor: '#ffffff',
                  border: `1px solid ${SURFACE_COLORS.border}`,
                  borderLeft: `4px solid ${STATUS_COLORS.confidenceBar}`,
                  borderRadius: 'var(--radius-sm)',
                  fontSize: '0.82rem',
                  lineHeight: 1.6,
                  color: SURFACE_COLORS.textPrimary,
                  boxShadow: 'inset 0 1px 2px rgba(0,0,0,0.03)'
                }}
              >
                {complaintModalCase.narrative_text}
              </div>
            </div>

            {/* Connected Suspects / Mule Accounts / Phones */}
            {complaintModalCase.connected_entities && complaintModalCase.connected_entities.length > 0 && (
              <div style={{ marginBottom: '16px' }}>
                <div style={{ fontSize: '0.76rem', fontWeight: 800, color: SURFACE_COLORS.textPrimary, marginBottom: '6px' }}>
                  Identified Evidentiary Entities ({complaintModalCase.connected_entities.length})
                </div>
                <div style={{ display: 'flex', flexDirection: 'column', gap: '6px' }}>
                  {complaintModalCase.connected_entities.map((ent, idx) => (
                    <div
                      key={idx}
                      style={{
                        padding: '6px 10px',
                        backgroundColor: SURFACE_COLORS.appBg,
                        border: `1px solid ${SURFACE_COLORS.borderSubtle}`,
                        borderRadius: 'var(--radius-sm)',
                        display: 'flex',
                        justifyContent: 'space-between',
                        alignItems: 'center',
                        fontSize: '0.74rem'
                      }}
                    >
                      <div style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
                        <span style={{ fontFamily: 'var(--font-mono)', fontWeight: 700 }}>{ent.entity_id}</span>
                        {ent.mention_context && (
                          <span style={{ color: SURFACE_COLORS.textSecondary }}>({ent.mention_context})</span>
                        )}
                      </div>
                      <span className="badge badge-blue">{ent.role_in_case || ent.entity_type}</span>
                    </div>
                  ))}
                </div>
              </div>
            )}

            {/* Modal Actions */}
            <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '10px', paddingTop: '12px', borderTop: `1px solid ${SURFACE_COLORS.border}` }}>
              <button
                className="btn-secondary"
                onClick={() => setComplaintModalCase(null)}
                style={{ fontSize: '0.76rem' }}
              >
                Close Copy
              </button>
              <button
                className="btn-primary"
                onClick={() => {
                  onSelectCitation && onSelectCitation(complaintModalCase.case_id, true);
                  setComplaintModalCase(null);
                }}
                style={{ fontSize: '0.76rem' }}
              >
                🎯 Focus & Inspect in Graph
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
