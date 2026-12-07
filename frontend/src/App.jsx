import { useState } from "react";
import Login from "./Login.jsx";
import AuditLog from "./pages/AuditLog.jsx";
import Incidents from "./pages/Incidents.jsx";
import Predict from "./pages/Predict.jsx";
import Resources from "./pages/Resources.jsx";
import Volunteers from "./pages/Volunteers.jsx";

const TABS = [
  { id: "incidents", label: "Incidents", Page: Incidents },
  { id: "predict", label: "Predict", Page: Predict },
  { id: "resources", label: "Resources", Page: Resources },
  { id: "volunteers", label: "Volunteers", Page: Volunteers, loginOnly: true },
  { id: "audit", label: "Audit log", Page: AuditLog, loginOnly: true },
];

export default function App() {
  const [user, setUser] = useState(localStorage.getItem("username"));
  const [tab, setTab] = useState("incidents");
  const [showLogin, setShowLogin] = useState(false);

  const tabs = TABS.filter((t) => !t.loginOnly || user);
  const { Page } = tabs.find((t) => t.id === tab) ?? tabs[0];

  function logout() {
    localStorage.clear();
    setUser(null);
  }

  return (
    <>
      <header>
        <h1>DEMS <small>Disaster &amp; Emergency Management</small></h1>
        <nav>
          {tabs.map((t) => (
            <button key={t.id} className={t.id === tab ? "tab active" : "tab"} onClick={() => setTab(t.id)}>
              {t.label}
            </button>
          ))}
        </nav>
        {user ? (
          <span className="user">
            {user} <button onClick={logout}>Log out</button>
          </span>
        ) : (
          <button onClick={() => setShowLogin(true)}>Admin login</button>
        )}
      </header>
      <main>
        <Page loggedIn={!!user} />
      </main>
      {showLogin && (
        <Login
          onDone={(name) => {
            setUser(name);
            setShowLogin(false);
          }}
          onCancel={() => setShowLogin(false)}
        />
      )}
    </>
  );
}
