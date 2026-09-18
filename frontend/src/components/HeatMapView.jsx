import React, { useEffect, useRef, useState } from 'react';
import L from 'leaflet';
import 'leaflet/dist/leaflet.css';
import { getCases } from '../api/apiClient';
import {
  SURFACE_COLORS,
  NODE_COLORS,
  RISK_SCALE,
  STATUS_COLORS
} from '../theme/tokens';

// City baseline coordinates
const CITY_CENTERS = {
  Varanasi: [25.3176, 82.9739],
  Lucknow: [26.8467, 80.9462],
  Gurugram: [28.4595, 77.0266]
};

export default function HeatMapView({ onSelectCase, activeCaseId = null }) {
  const mapContainerRef = useRef(null);
  const mapRef = useRef(null);
  const markersRef = useRef([]);

  const [cases, setCases] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [filterType, setFilterType] = useState('all'); // 'all', 'physical', 'cyber'
  const [selectedCity, setSelectedCity] = useState('All');

  // Fetch real cases on component mount
  useEffect(() => {
    let isMounted = true;
    setLoading(true);
    setError(null);

    getCases()
      .then((data) => {
        if (isMounted) {
          setCases(Array.isArray(data) ? data : []);
          setError(null);
        }
      })
      .catch((err) => {
        if (isMounted) {
          console.error('Failed to fetch real cases for heatmap:', err);
          setError('Failed to load spatial case data');
        }
      })
      .finally(() => {
        if (isMounted) {
          setLoading(false);
        }
      });

    return () => {
      isMounted = false;
    };
  }, []);

  // Initialize Leaflet Map with light tile layer
  useEffect(() => {
    if (!mapContainerRef.current) return;

    if (mapRef.current) {
      mapRef.current.remove();
    }

    // Initialize Leaflet map centered on Uttar Pradesh / Haryana corridor
    const map = L.map(mapContainerRef.current, {
      center: [26.8, 80.9],
      zoom: 6,
      zoomControl: true,
      attributionControl: false
    });

    // Light-themed tile layer from CartoDB
    L.tileLayer('https://{s}.basemaps.cartocdn.com/light_all/{z}/{x}/{y}{r}.png', {
      maxZoom: 19,
      subdomains: 'abcd'
    }).addTo(map);

    mapRef.current = map;

    return () => {
      map.remove();
      mapRef.current = null;
    };
  }, []);

  // Update markers when cases, filters, or activeCaseId change
  useEffect(() => {
    if (!mapRef.current) return;
    const map = mapRef.current;

    // Clear existing markers
    markersRef.current.forEach((m) => m.remove());
    markersRef.current = [];

    const filtered = cases.filter((c) => {
      if (filterType !== 'all' && c.type !== filterType) return false;
      if (selectedCity !== 'All' && c.city?.toLowerCase() !== selectedCity.toLowerCase()) return false;
      return true;
    });

    filtered.forEach((c) => {
      if (!c.lat || !c.lng) return;

      const isPhysical = c.type === 'physical';
      const isSelected = c.id === activeCaseId;
      const markerColor = isPhysical ? NODE_COLORS.Case : RISK_SCALE.high;
      const lossVal = Number(c.loss) || 0;
      const radius = Math.min(22, Math.max(7, Math.sqrt(lossVal) / 28));

      const marker = L.circleMarker([c.lat, c.lng], {
        radius: isSelected ? radius + 5 : radius,
        fillColor: markerColor,
        color: isSelected ? STATUS_COLORS.confidenceBar : '#ffffff',
        weight: isSelected ? 3 : 1.5,
        opacity: 1,
        fillOpacity: isSelected ? 0.9 : 0.65
      });

      const popupHtml = `
        <div style="font-family: sans-serif; font-size: 12px; color: ${SURFACE_COLORS.textPrimary}; min-width: 190px;">
          <div style="font-weight: bold; margin-bottom: 2px; color: ${STATUS_COLORS.confidenceBar};">${c.id}</div>
          <div style="color: ${SURFACE_COLORS.textPrimary}; font-size: 11px; font-weight: 600; margin-bottom: 3px;">${c.title || c.id}</div>
          <div style="color: ${SURFACE_COLORS.textSecondary}; font-size: 10px; margin-bottom: 5px;">📍 ${c.location_name || c.city || 'Unknown'}</div>
          <div style="display: flex; justify-content: space-between; margin-bottom: 8px; font-size: 11px;">
            <span style="font-weight: 700; color: ${markerColor};">${(c.type || 'case').toUpperCase()}</span>
            <span style="font-weight: 600;">Rs. ${lossVal.toLocaleString()}</span>
          </div>
          <button id="popup-btn-${c.id}" style="
            background: ${SURFACE_COLORS.activeNavBg}; color: ${SURFACE_COLORS.activeNavText}; border: none; border-radius: 4px;
            padding: 5px 8px; font-size: 11px; font-weight: bold; cursor: pointer; width: 100%;
          ">Inspect in Details</button>
        </div>
      `;

      marker.bindPopup(popupHtml);
      marker.on('popupopen', () => {
        const btn = document.getElementById(`popup-btn-${c.id}`);
        if (btn) {
          btn.onclick = () => {
            if (onSelectCase) onSelectCase(c.id);
          };
        }
      });

      marker.addTo(map);
      markersRef.current.push(marker);
    });
  }, [cases, filterType, selectedCity, activeCaseId, onSelectCase]);

  // Center on city
  const handleCityFocus = (city) => {
    setSelectedCity(city);
    if (!mapRef.current) return;

    if (city === 'All') {
      mapRef.current.setView([26.8, 80.9], 6);
    } else if (CITY_CENTERS[city]) {
      mapRef.current.setView(CITY_CENTERS[city], 12);
    }
  };

  const filteredCount = cases.filter((c) => {
    if (filterType !== 'all' && c.type !== filterType) return false;
    if (selectedCity !== 'All' && c.city?.toLowerCase() !== selectedCity.toLowerCase()) return false;
    return true;
  }).length;

  return (
    <div id="heat-map-container" style={{ display: 'flex', flexDirection: 'column', height: '100%', gap: '10px' }}>
      {/* Filter Toolbar */}
      <div
        style={{
          display: 'flex',
          justifyContent: 'space-between',
          alignItems: 'center',
          flexWrap: 'wrap',
          gap: '8px',
          paddingBottom: '6px',
          borderBottom: `1px solid ${SURFACE_COLORS.border}`
        }}
      >
        {/* Domain Filter */}
        <div style={{ display: 'flex', gap: '4px' }}>
          {['all', 'physical', 'cyber'].map((t) => (
            <button
              key={t}
              className={`btn-secondary ${filterType === t ? 'active' : ''}`}
              onClick={() => setFilterType(t)}
              style={{
                fontSize: '0.70rem',
                padding: '3px 8px',
                backgroundColor: filterType === t ? SURFACE_COLORS.activeNavBg : SURFACE_COLORS.cardBg,
                color: filterType === t ? '#ffffff' : SURFACE_COLORS.textPrimary,
                borderColor: filterType === t ? SURFACE_COLORS.activeNavBg : SURFACE_COLORS.border
              }}
            >
              {t === 'all' ? 'All Incidents' : t === 'physical' ? 'Physical' : 'Cybercrime'}
            </button>
          ))}
        </div>

        {/* City Filter */}
        <div style={{ display: 'flex', gap: '4px' }}>
          {['All', 'Varanasi', 'Lucknow', 'Gurugram'].map((city) => (
            <button
              key={city}
              className="btn-secondary"
              onClick={() => handleCityFocus(city)}
              style={{
                fontSize: '0.68rem',
                padding: '3px 6px',
                borderColor: selectedCity === city ? STATUS_COLORS.confidenceBar : SURFACE_COLORS.border,
                color: selectedCity === city ? STATUS_COLORS.confidenceBar : SURFACE_COLORS.textSecondary
              }}
            >
              {city}
            </button>
          ))}
        </div>
      </div>

      {/* Map Element */}
      <div style={{ position: 'relative', flex: 1, minHeight: '280px' }}>
        {loading && (
          <div
            style={{
              position: 'absolute',
              inset: 0,
              zIndex: 1000,
              backgroundColor: 'rgba(255, 255, 255, 0.8)',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
              color: STATUS_COLORS.confidenceBar,
              fontSize: '0.85rem',
              fontWeight: 600,
              borderRadius: 'var(--radius-md)'
            }}
          >
            Loading spatial case intelligence...
          </div>
        )}

        {error && (
          <div
            style={{
              position: 'absolute',
              top: '10px',
              left: '10px',
              right: '10px',
              zIndex: 1000,
              backgroundColor: RISK_SCALE.highBg,
              border: `1px solid ${RISK_SCALE.highBorder}`,
              color: RISK_SCALE.high,
              padding: '6px 12px',
              borderRadius: '4px',
              fontSize: '0.75rem'
            }}
          >
            ⚠️ {error}
          </div>
        )}

        <div
          ref={mapContainerRef}
          id="leaflet-map-canvas"
          style={{
            width: '100%',
            height: '100%',
            minHeight: '280px',
            borderRadius: 'var(--radius-md)',
            overflow: 'hidden',
            border: `1px solid ${SURFACE_COLORS.border}`
          }}
        />
      </div>

      {/* Map Legend */}
      <div
        style={{
          display: 'flex',
          justifyContent: 'space-between',
          alignItems: 'center',
          fontSize: '0.72rem',
          color: SURFACE_COLORS.textSecondary,
          padding: '4px 8px',
          backgroundColor: SURFACE_COLORS.cardBg,
          borderRadius: 'var(--radius-sm)',
          border: `1px solid ${SURFACE_COLORS.border}`
        }}
      >
        <div style={{ display: 'flex', gap: '10px' }}>
          <span style={{ color: NODE_COLORS.Case }}>● Physical FIRs</span>
          <span style={{ color: RISK_SCALE.high }}>● Cybercrimes</span>
          <span style={{ color: STATUS_COLORS.confidenceBar }}>Active: {filteredCount} cases</span>
        </div>
        <div>Radius scaled by loss (Rs)</div>
      </div>
    </div>
  );
}
