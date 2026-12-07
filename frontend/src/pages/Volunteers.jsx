import { useState } from "react";
import { api, useApi } from "../api.js";

export default function Volunteers() {
  const { data: volunteers, error, reload } = useApi("/volunteers");
  const { data: active } = useApi("/incidents?status=Active");
  const [actionError, setActionError] = useState(null);

  if (error) return <p className="error">{error}</p>;
  if (!volunteers || !active) return <p>Loading…</p>;

  const run = (promise) => promise.then(() => { setActionError(null); reload(); }, (e) => setActionError(e.message));
  const deploy = (v, incidentId) =>
    run(api(`/volunteers/${v.id}/deploy`, { method: "PATCH", body: { incident_id: incidentId ? +incidentId : null } }));

  return (
    <div className="page">
      <h2>Volunteers</h2>
      <NewVolunteer onSaved={reload} />
      {actionError && <p className="error">{actionError}</p>}
      <table className="card">
        <thead>
          <tr><th>Name</th><th>Phone</th><th>Skill</th><th>Assignment</th><th /></tr>
        </thead>
        <tbody>
          {volunteers.map((v) => (
            <tr key={v.id}>
              <td>{v.name}</td>
              <td>{v.phone}</td>
              <td>{v.skill}</td>
              <td>
                <select value={v.incident_id ?? ""} onChange={(e) => deploy(v, e.target.value)}>
                  <option value="">Available</option>
                  {/* keep the current assignment listed even if that incident is no longer active */}
                  {v.incident_id && !active.some((i) => i.id === v.incident_id) && (
                    <option value={v.incident_id}>#{v.incident_id} {v.incident_title}</option>
                  )}
                  {active.map((i) => <option key={i.id} value={i.id}>#{i.id} {i.title}</option>)}
                </select>
              </td>
              <td>
                <button className="danger" title="Remove"
                  onClick={() => confirm(`Remove ${v.name}?`) && run(api(`/volunteers/${v.id}`, { method: "DELETE" }))}>
                  ✕
                </button>
              </td>
            </tr>
          ))}
          {volunteers.length === 0 && <tr><td colSpan={5} className="hint">No volunteers yet.</td></tr>}
        </tbody>
      </table>
    </div>
  );
}

function NewVolunteer({ onSaved }) {
  const empty = { name: "", phone: "", skill: "" };
  const [form, setForm] = useState(empty);
  const [error, setError] = useState(null);
  const set = (key) => (e) => setForm({ ...form, [key]: e.target.value });

  async function submit(e) {
    e.preventDefault();
    try {
      await api("/volunteers", { method: "POST", body: form });
      setForm(empty);
      setError(null);
      onSaved();
    } catch (err) {
      setError(err.message);
    }
  }

  return (
    <form className="card row form-inline" onSubmit={submit}>
      <input placeholder="Name" value={form.name} onChange={set("name")} required />
      <input placeholder="Phone" value={form.phone} onChange={set("phone")} />
      <input placeholder="Skill (e.g. Medic)" value={form.skill} onChange={set("skill")} />
      <button className="primary">Add volunteer</button>
      {error && <span className="error">{error}</span>}
    </form>
  );
}
