import { useState } from "react";
import { CircleMarker, Popup } from "react-leaflet";
import { api, useApi } from "../api.js";
import { CATEGORIES, COLORS, ClickToPick, Legend, WorldMap } from "../map.jsx";

const STATUSES = ["Active", "Contained", "Resolved"];
const SEVERITIES = ["Low", "Medium", "High", "Critical"];

export default function Incidents({ loggedIn }) {
  const { data: incidents, error, reload } = useApi("/incidents");
  const [filter, setFilter] = useState("Active");
  const [spot, setSpot] = useState(null); // where a new incident will go
  const [actionError, setActionError] = useState(null);

  if (error) return <p className="error">{error}</p>;
  if (!incidents) return <p>Loading…</p>;

  const shown = incidents.filter((i) => filter === "All" || i.status === filter);
  const count = (s) => incidents.filter((i) => i.status === s).length;
  const run = (promise) => promise.then(reload, (e) => setActionError(e.message));

  return (
    <div className="split">
      <section>
        <WorldMap>
          {loggedIn && <ClickToPick onPick={setSpot} />}
          {shown.map((i) => (
            <CircleMarker key={i.id} center={[i.latitude, i.longitude]} radius={6}
              pathOptions={{ color: COLORS[i.category], fillOpacity: 0.6, weight: 1 }}>
              <Popup>
                <b>{i.title}</b><br />{i.category} · {i.severity} · {i.status}<br />{i.occurred_on}
              </Popup>
            </CircleMarker>
          ))}
          {spot && (
            <CircleMarker center={[spot.latitude, spot.longitude]} radius={10}
              pathOptions={{ color: "#111", dashArray: "4", fillOpacity: 0 }} />
          )}
        </WorldMap>
        <Legend />
      </section>

      <aside>
        <div className="stats">
          {STATUSES.map((s) => (
            <div key={s} className="card stat"><b>{count(s)}</b>{s}</div>
          ))}
        </div>

        {loggedIn &&
          (spot ? (
            <NewIncident spot={spot} onSaved={() => { setSpot(null); reload(); }} onCancel={() => setSpot(null)} />
          ) : (
            <p className="hint">Click the map to report a new incident there.</p>
          ))}

        <div className="row">
          <h2>Incidents</h2>
          <select value={filter} onChange={(e) => setFilter(e.target.value)}>
            {["All", ...STATUSES].map((s) => <option key={s}>{s}</option>)}
          </select>
        </div>
        {actionError && <p className="error">{actionError}</p>}
        <ul className="list">
          {shown.map((i) => (
            <li key={i.id}>
              <i className="dot" style={{ background: COLORS[i.category] }} />
              <div className="grow">
                <div>{i.title}</div>
                <small>{i.category} · {i.occurred_on}</small>
              </div>
              <span className={`badge ${i.severity}`}>{i.severity}</span>
              {loggedIn && (
                <>
                  <select value={i.status}
                    onChange={(e) => run(api(`/incidents/${i.id}`, { method: "PATCH", body: { status: e.target.value } }))}>
                    {STATUSES.map((s) => <option key={s}>{s}</option>)}
                  </select>
                  <button className="danger" title="Delete"
                    onClick={() => confirm(`Delete "${i.title}"?`) && run(api(`/incidents/${i.id}`, { method: "DELETE" }))}>
                    ✕
                  </button>
                </>
              )}
            </li>
          ))}
          {shown.length === 0 && <li className="hint">No {filter.toLowerCase()} incidents.</li>}
        </ul>
      </aside>
    </div>
  );
}

function NewIncident({ spot, onSaved, onCancel }) {
  const [form, setForm] = useState({ title: "", category: CATEGORIES[0], severity: "Medium" });
  const [error, setError] = useState(null);
  const set = (key) => (e) => setForm({ ...form, [key]: e.target.value });

  async function submit(e) {
    e.preventDefault();
    try {
      await api("/incidents", { method: "POST", body: { ...form, ...spot } });
      onSaved();
    } catch (err) {
      setError(err.message);
    }
  }

  return (
    <form className="card form" onSubmit={submit}>
      <h3>New incident at {spot.latitude}, {spot.longitude}</h3>
      <input placeholder="Title" value={form.title} onChange={set("title")} required />
      <select value={form.category} onChange={set("category")}>
        {CATEGORIES.map((c) => <option key={c}>{c}</option>)}
      </select>
      <select value={form.severity} onChange={set("severity")}>
        {SEVERITIES.map((s) => <option key={s}>{s}</option>)}
      </select>
      {error && <p className="error">{error}</p>}
      <div className="row">
        <button type="button" onClick={onCancel}>Cancel</button>
        <button className="primary">Save</button>
      </div>
    </form>
  );
}
