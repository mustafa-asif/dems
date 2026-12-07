import { useState } from "react";
import { api } from "./api.js";

export default function Login({ onDone, onCancel }) {
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState(null);

  async function submit(e) {
    e.preventDefault();
    try {
      const res = await api("/login", { method: "POST", body: { username, password } });
      localStorage.setItem("token", res.token);
      localStorage.setItem("username", res.username);
      onDone(res.username);
    } catch (err) {
      setError(err.message);
    }
  }

  return (
    <div className="overlay" onClick={onCancel}>
      <form className="card modal" onSubmit={submit} onClick={(e) => e.stopPropagation()}>
        <h2>Admin login</h2>
        <input placeholder="Username" value={username} onChange={(e) => setUsername(e.target.value)} autoFocus />
        <input placeholder="Password" type="password" value={password} onChange={(e) => setPassword(e.target.value)} />
        {error && <p className="error">{error}</p>}
        <div className="row">
          <button type="button" onClick={onCancel}>Cancel</button>
          <button className="primary">Log in</button>
        </div>
      </form>
    </div>
  );
}
