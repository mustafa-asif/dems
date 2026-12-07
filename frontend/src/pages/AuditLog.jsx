import { useApi } from "../api.js";

export default function AuditLog() {
  const { data: logs, error } = useApi("/audit-logs");

  if (error) return <p className="error">{error}</p>;
  if (!logs) return <p>Loading…</p>;

  return (
    <div className="page">
      <h2>Audit log <small>(latest 200)</small></h2>
      <table className="card">
        <thead>
          <tr><th>When</th><th>User</th><th>Action</th><th>Details</th></tr>
        </thead>
        <tbody>
          {logs.map((l) => (
            <tr key={l.id}>
              <td>{new Date(l.created_at).toLocaleString()}</td>
              <td>{l.username}</td>
              <td>{l.action}</td>
              <td>{l.details}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
