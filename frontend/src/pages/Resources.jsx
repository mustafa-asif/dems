import { useState } from "react";
import { api, useApi } from "../api.js";

export default function Resources({ loggedIn }) {
  const { data: resources, error, reload } = useApi("/resources");

  if (error) return <p className="error">{error}</p>;
  if (!resources) return <p>Loading…</p>;

  return (
    <div className="page">
      <h2>Resources</h2>
      <table className="card">
        <thead>
          <tr><th>Resource</th><th>In stock</th>{loggedIn && <th>Set stock</th>}</tr>
        </thead>
        <tbody>
          {resources.map((r) => (
            <tr key={r.id}>
              <td>{r.name}</td>
              <td>{r.quantity.toLocaleString()} {r.unit}</td>
              {loggedIn && <td><StockEditor resource={r} onSaved={reload} /></td>}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function StockEditor({ resource, onSaved }) {
  const [value, setValue] = useState(resource.quantity);
  const [error, setError] = useState(null);

  async function save(e) {
    e.preventDefault();
    try {
      await api(`/resources/${resource.id}`, { method: "PATCH", body: { quantity: +value } });
      setError(null);
      onSaved();
    } catch (err) {
      setError(err.message);
    }
  }

  return (
    <form className="row" onSubmit={save}>
      <input type="number" min="0" value={value} onChange={(e) => setValue(e.target.value)} />
      <button disabled={+value === resource.quantity}>Save</button>
      {error && <span className="error">{error}</span>}
    </form>
  );
}
