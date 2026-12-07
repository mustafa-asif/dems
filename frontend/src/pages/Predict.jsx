import { useEffect, useState } from "react";
import { CircleMarker } from "react-leaflet";
import { api } from "../api.js";
import { COLORS, ClickToPick, WorldMap } from "../map.jsx";

const MONTHS = ["January", "February", "March", "April", "May", "June", "July",
  "August", "September", "October", "November", "December"];

export default function Predict() {
  const [spot, setSpot] = useState(null);
  const [month, setMonth] = useState(new Date().getMonth() + 1);
  const [result, setResult] = useState(null);
  const [error, setError] = useState(null);

  useEffect(() => {
    if (!spot) return;
    setError(null);
    api("/predict", { method: "POST", body: { ...spot, month } }).then(setResult, (e) => setError(e.message));
  }, [spot, month]);

  return (
    <div className="split">
      <section>
        <WorldMap>
          <ClickToPick onPick={setSpot} />
          {spot && <CircleMarker center={[spot.latitude, spot.longitude]} radius={9} pathOptions={{ color: "#111" }} />}
        </WorldMap>
      </section>

      <aside>
        <h2>Predict disaster type</h2>
        <p className="hint">
          Pick a place on the map and a month. The model answers: <i>if a disaster is reported here in this
          month, which type is it most likely to be?</i> It does not say whether a disaster will happen.
        </p>
        <label>
          Month{" "}
          <select value={month} onChange={(e) => setMonth(+e.target.value)}>
            {MONTHS.map((m, i) => <option key={m} value={i + 1}>{m}</option>)}
          </select>
        </label>

        {!spot && <p className="hint">Click the map to choose a place.</p>}
        {error && <p className="error">{error}</p>}
        {spot && result && (
          <div className="card">
            <h3>{spot.latitude}, {spot.longitude} in {MONTHS[month - 1]}</h3>
            {result.map((r) => (
              <div key={r.category} className="bar-row">
                <span>{r.category}</span>
                <div className="bar">
                  <div style={{ width: `${r.probability * 100}%`, background: COLORS[r.category] }} />
                </div>
                <b>{Math.round(r.probability * 100)}%</b>
              </div>
            ))}
          </div>
        )}

        <p className="hint small">
          Random Forest trained on 19,565 events from 2002–2025 (NASA EONET and USGS earthquakes of magnitude 6+),
          using only location and month. Macro F1 0.84 on held-out data. Far from past events, its answers are guesses.
        </p>
      </aside>
    </div>
  );
}
