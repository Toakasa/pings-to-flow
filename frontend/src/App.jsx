// frontend/src/App.jsx
// frontend/src/App.jsx
import React, { useEffect, useRef, useState } from "react";
import maplibregl from "maplibre-gl";
import { fetchStatus, fetchBundle, BACKEND_URL } from "./api";
import { registerPMTilesProtocol } from "./pmtiles-protocol";

/**
 * PMTiles URL (Option B)
 * Must point to a PUBLICLY readable .pmtiles file in GCS
 */
const PMTILES_URL =
  import.meta.env.VITE_PMTILES_URL ||
  "https://storage.googleapis.com/pings-to-flow/LA/LA.pmtiles";

/**
 * Assumptions about PMTiles contents:
 *  - Vector source contains layers:
 *      - "edges"  with properties { edge_id }
 *      - "zones"  with properties { zone_id }
 *  - Feature IDs inside PMTiles are set to:
 *      edge_id  (for edges)
 *      zone_id  (for zones)
 */

const App = () => {
  const mapContainerRef = useRef(null);
  const mapRef = useRef(null);

  // ---------- App state ----------
  const [status, setStatus] = useState(null);

  const [selectedEdges, setSelectedEdges] = useState([]);
  const [originZone, setOriginZone] = useState(null);
  const [destZone, setDestZone] = useState(null);

  const [goal, setGoal] = useState(1);
  const [loading, setLoading] = useState(false);
  const [lastInfo, setLastInfo] = useState("");
  const [error, setError] = useState("");

  // Track previously highlighted items so we can clear feature-state
  const lastBundleEdgesRef = useRef([]);
  const lastZoneStatesRef = useRef([]);

  // ---------- Load backend status ----------
  useEffect(() => {
    const loadStatus = async () => {
      try {
        const s = await fetchStatus();
        setStatus(s);
      } catch (err) {
        console.error(err);
        setError("Cannot reach backend /status");
      }
    };
    loadStatus();
  }, []);

  // ---------- Initialize MapLibre + PMTiles ----------
  useEffect(() => {
    if (!mapContainerRef.current || mapRef.current) return;

    // Register pmtiles:// protocol (once)
    registerPMTilesProtocol(PMTILES_URL);

    const map = new maplibregl.Map({
      container: mapContainerRef.current,
      style: {
        version: 8,
        sources: {
          la: {
            type: "vector",
            url: `pmtiles://${PMTILES_URL}`,
            minzoom: 8,
            maxzoom: 20
          }
        },
        layers: [
          // ---- Base road network ----
          {
            id: "edges-base",
            type: "line",
            source: "la",
            "source-layer": "edges",
            paint: {
              "line-color": "#9ca3af",
              "line-width": 1
            }
          },

          // ---- Zones (OD selection) ----
          {
            id: "zones-fill",
            type: "fill",
            source: "la",
            "source-layer": "zones",
            paint: {
              "fill-color": [
                "case",
                ["==", ["feature-state", "role"], "origin"],
                "#22c55e",
                ["==", ["feature-state", "role"], "destination"],
                "#ef4444",
                "#d1d5db"
              ],
              "fill-opacity": 0.35
            }
          },
          {
            id: "zones-outline",
            type: "line",
            source: "la",
            "source-layer": "zones",
            paint: {
              "line-color": "#6b7280",
              "line-width": 1
            }
          },

          // ---- Flow bundle overlay (feature-state driven) ----
          {
            id: "edges-bundle",
            type: "line",
            source: "la",
            "source-layer": "edges",
            paint: {
              "line-color": "#2563eb",
              "line-width": [
                "interpolate",
                ["linear"],
                ["coalesce", ["feature-state", "flowNorm"], 0],
                0,
                0,
                1,
                10
              ],
              "line-opacity": [
                "case",
                ["boolean", ["feature-state", "inBundle"], false],
                0.9,
                0.0
              ]
            }
          },

          // ---- Selected edges (manual selection) ----
          {
            id: "edges-selected",
            type: "line",
            source: "la",
            "source-layer": "edges",
            filter: ["in", ["get", "edge_id"], ["literal", []]],
            paint: {
              "line-color": "#dc2626",
              "line-width": 4
            }
          }
        ]
      },
      center: [-118.27, 34.03], // Los Angeles
      zoom: 12
    });

    mapRef.current = map;

    // ---------- Edge click: toggle selection ----------
    map.on("click", "edges-base", (e) => {
      const f = e.features && e.features[0];
      if (!f) return;

      const eid = Number(f.properties?.edge_id);
      if (Number.isNaN(eid)) return;

      setSelectedEdges((prev) =>
        prev.includes(eid)
          ? prev.filter((x) => x !== eid)
          : [...prev, eid]
      );
    });

    // ---------- Zone click: origin / destination ----------
    map.on("click", "zones-fill", (e) => {
      const f = e.features && e.features[0];
      if (!f) return;

      const zid = String(f.properties?.zone_id || "");
      if (!zid) return;

      if (!originZone) {
        setOriginZone(zid);
      } else if (!destZone) {
        setDestZone(zid);
      } else {
        // Reset cycle
        setOriginZone(zid);
        setDestZone(null);
      }
    });

    return () => {
      map.remove();
      mapRef.current = null;
    };
  }, [originZone, destZone]);

  // ---------- Update selected edges layer ----------
  useEffect(() => {
    const map = mapRef.current;
    if (!map || !map.getLayer("edges-selected")) return;

    map.setFilter("edges-selected", [
      "in",
      ["get", "edge_id"],
      ["literal", selectedEdges]
    ]);
  }, [selectedEdges]);

  // ---------- Update zone feature-state (origin / dest) ----------
  useEffect(() => {
    const map = mapRef.current;
    if (!map) return;

    // Clear old zone states
    lastZoneStatesRef.current.forEach((zid) => {
      map.setFeatureState(
        { source: "la", sourceLayer: "zones", id: zid },
        { role: null }
      );
    });

    const next = [];

    if (originZone) {
      map.setFeatureState(
        { source: "la", sourceLayer: "zones", id: originZone },
        { role: "origin" }
      );
      next.push(originZone);
    }

    if (destZone) {
      map.setFeatureState(
        { source: "la", sourceLayer: "zones", id: destZone },
        { role: "destination" }
      );
      next.push(destZone);
    }

    lastZoneStatesRef.current = next;
  }, [originZone, destZone]);

  // ---------- Compute flow bundle ----------
  const handleComputeBundle = async () => {
    setError("");
    setLastInfo("");

    try {
      setLoading(true);

      const body = {
        goal,
        selected_edges: selectedEdges,
        include_paths: false,
        max_paths: 100
      };

      if ([2, 3, 4, 6].includes(goal) && !originZone) {
        throw new Error("Origin zone required for this goal");
      }
      if ([2, 3, 5, 7].includes(goal) && !destZone) {
        throw new Error("Destination zone required for this goal");
      }

      if ([2, 3, 4, 6].includes(goal)) body.origin_id = originZone;
      if ([2, 3, 5, 7].includes(goal)) body.dest_id = destZone;

      const data = await fetchBundle(body);

      applyBundleToMap(data.bundle || {});
      setLastInfo(
        `Bundle edges: ${Object.keys(data.bundle || {}).length}, paths: ${
          data.num_paths ?? 0
        }`
      );
    } catch (err) {
      console.error(err);
      setError(err.message || String(err));
    } finally {
      setLoading(false);
    }
  };

  // ---------- Apply bundle via feature-state ----------
  const applyBundleToMap = (bundle) => {
    const map = mapRef.current;
    if (!map) return;

    // Clear previous bundle
    lastBundleEdgesRef.current.forEach((eid) => {
      map.setFeatureState(
        { source: "la", sourceLayer: "edges", id: eid },
        { inBundle: false, flowNorm: 0 }
      );
    });

    const entries = Object.entries(bundle);
    if (!entries.length) {
      lastBundleEdgesRef.current = [];
      return;
    }

    const maxFlow = Math.max(
      ...entries.map(([, v]) => Number(v) || 0),
      1e-6
    );

    const updated = [];
    for (const [eidStr, flow] of entries) {
      const eid = Number(eidStr);
      if (Number.isNaN(eid)) continue;

      map.setFeatureState(
        { source: "la", sourceLayer: "edges", id: eid },
        {
          inBundle: true,
          flowNorm: Number(flow) / maxFlow
        }
      );
      updated.push(eid);
    }

    lastBundleEdgesRef.current = updated;
  };

  // ---------- UI ----------
  return (
    <div className="app-root">
      <div className="map-container" ref={mapContainerRef} />

      <div className="sidebar">
        <h2>Pings → Flow Bundles</h2>

        <div className="section">
          <div className="label">Backend</div>
          <div className="mono small">{BACKEND_URL}</div>
          <div className="label" style={{ marginTop: 6 }}>
            PMTiles
          </div>
          <div className="mono small">{PMTILES_URL}</div>
        </div>

        <div className="section">
          <div className="label">Status</div>
          {status ? (
            <ul className="small">
              <li>City: {status.city}</li>
              <li>Trips: {status.trips}</li>
              <li>Edges: {status.edges}</li>
              <li>Nodes: {status.nodes}</li>
            </ul>
          ) : (
            <div className="small">Loading…</div>
          )}
        </div>

        <div className="section">
          <div className="label">Goal</div>
          <select value={goal} onChange={(e) => setGoal(Number(e.target.value))}>
            <option value={1}>1 – Paths through selected edges</option>
            <option value={2}>2 – Paths between O–D</option>
            <option value={3}>3 – O–D through selected edges</option>
            <option value={4}>4 – All paths from Origin</option>
            <option value={5}>5 – All paths to Destination</option>
            <option value={6}>6 – Origin through selected edges</option>
            <option value={7}>7 – Selected edges to Destination</option>
          </select>
        </div>

        <div className="section">
          <div className="label">Origin / Destination</div>
          <div className="small">Origin: {originZone || "—"}</div>
          <div className="small">Destination: {destZone || "—"}</div>
        </div>

        <div className="section">
          <div className="label">Selected edges</div>
          <div className="edges-box small">
            {selectedEdges.length ? selectedEdges.join(", ") : "None"}
          </div>
          <button
            className="btn secondary"
            onClick={() => setSelectedEdges([])}
          >
            Clear edges
          </button>
        </div>

        <div className="section">
          <button
            className="btn primary"
            disabled={loading}
            onClick={handleComputeBundle}
          >
            {loading ? "Computing…" : "Compute Flow Bundle"}
          </button>
        </div>

        {lastInfo && <div className="section small info">ℹ {lastInfo}</div>}
        {error && <div className="section small error">⚠ {error}</div>}
      </div>
    </div>
  );
};

export default App;


