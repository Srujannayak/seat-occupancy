import React, { useState, useEffect } from 'react';
import { BrowserRouter as Router, Routes, Route, NavLink } from 'react-router-dom';
import LiveDashboard from './components/LiveDashboard';
import Analytics from './components/Analytics';
import Login from './components/Login';
import { LayoutDashboard, BarChart2, Settings, Monitor, LogOut, User } from 'lucide-react';

const STYLES = `
  @import url('https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@400;500;600;700&family=Syne:wght@600;700;800&display=swap');

  :root {
    --bg:           #0d0f0f;
    --surface:      #141717;
    --surface2:     #1a1e1e;
    --border:       #242a2a;
    --border2:      #2f3737;
    --accent:       #00e5a0;
    --accent-dim:   rgba(0, 229, 160, 0.10);
    --accent-glow:  rgba(0, 229, 160, 0.20);
    --amber:        #f5a623;
    --amber-dim:    rgba(245, 166, 35, 0.10);
    --red:          #ff4d4d;
    --red-dim:      rgba(255, 77, 77, 0.10);
    --blue:         #4d9fff;
    --blue-dim:     rgba(77, 159, 255, 0.10);
    --text:         #e2eeea;
    --text-muted:   #5e7870;
    --text-dim:     #334440;
    --sidebar-w:    230px;
    --font-mono:    'JetBrains Mono', monospace;
    --font-display: 'Syne', sans-serif;
    --radius:       8px;
  }

  *, *::before, *::after { box-sizing: border-box; margin: 0; padding: 0; }

  body {
    background: var(--bg);
    color: var(--text);
    font-family: var(--font-mono);
    font-size: 13px;
    -webkit-font-smoothing: antialiased;
  }

  /* ─── LAYOUT ─── */
  .ss-layout {
    display: flex;
    height: 100vh;
    overflow: hidden;
  }

  /* ─── SIDEBAR ─── */
  .ss-sidebar {
    width: var(--sidebar-w);
    background: var(--surface);
    border-right: 1px solid var(--border);
    display: flex;
    flex-direction: column;
    flex-shrink: 0;
    position: relative;
    overflow: hidden;
  }

  /* scanline texture */
  .ss-sidebar::after {
    content: '';
    position: absolute;
    inset: 0;
    background: repeating-linear-gradient(
      to bottom,
      transparent 0px,
      transparent 3px,
      rgba(0, 229, 160, 0.012) 3px,
      rgba(0, 229, 160, 0.012) 4px
    );
    pointer-events: none;
    z-index: 0;
  }

  .ss-sidebar > * { position: relative; z-index: 1; }

  /* brand */
  .ss-brand {
    padding: 20px 18px 18px;
    display: flex;
    align-items: center;
    gap: 11px;
    border-bottom: 1px solid var(--border);
  }

  .ss-brand-icon {
    width: 34px;
    height: 34px;
    background: var(--accent-dim);
    border: 1px solid rgba(0, 229, 160, 0.35);
    border-radius: 7px;
    display: grid;
    place-items: center;
    color: var(--accent);
    flex-shrink: 0;
    box-shadow: inset 0 0 12px rgba(0,229,160,0.06);
  }

  .ss-brand-name {
    font-family: var(--font-display);
    font-weight: 800;
    font-size: 15px;
    letter-spacing: -0.4px;
    color: var(--text);
    line-height: 1.1;
  }

  .ss-brand-sub {
    font-size: 8px;
    color: var(--accent);
    letter-spacing: 2.5px;
    font-weight: 500;
    margin-top: 2px;
    opacity: 0.8;
  }

  /* nav section label */
  .ss-nav-label {
    font-size: 9px;
    color: var(--text-dim);
    letter-spacing: 3px;
    font-weight: 700;
    padding: 18px 18px 8px;
    text-transform: uppercase;
  }

  .ss-nav {
    display: flex;
    flex-direction: column;
    gap: 2px;
    padding: 0 10px;
  }

  .ss-nav-link {
    display: flex;
    align-items: center;
    gap: 10px;
    padding: 9px 10px;
    border-radius: 6px;
    font-size: 12px;
    font-weight: 500;
    color: var(--text-muted);
    text-decoration: none;
    border: 1px solid transparent;
    transition: color 0.15s, background 0.15s, border-color 0.15s;
    position: relative;
    letter-spacing: 0.3px;
  }

  .ss-nav-link:hover {
    color: var(--text);
    background: var(--surface2);
    border-color: var(--border);
  }

  .ss-nav-link.active {
    color: var(--accent);
    background: var(--accent-dim);
    border-color: rgba(0, 229, 160, 0.22);
  }

  .ss-nav-link.active::before {
    content: '';
    position: absolute;
    left: -10px;
    top: 50%;
    transform: translateY(-50%);
    width: 3px;
    height: 18px;
    background: var(--accent);
    border-radius: 0 2px 2px 0;
    box-shadow: 0 0 6px var(--accent);
  }

  .ss-nav-icon {
    display: flex;
    align-items: center;
    justify-content: center;
    width: 18px;
    flex-shrink: 0;
  }

  /* spacer */
  .ss-spacer { flex: 1; }

  .ss-divider {
    height: 1px;
    background: var(--border);
    margin: 6px 0;
  }

  /* user section */
  .ss-user-section {
    padding: 12px 14px;
    display: flex;
    align-items: center;
    gap: 10px;
  }

  .ss-user-avatar {
    width: 30px;
    height: 30px;
    background: linear-gradient(135deg, #1a3530, #0c3d2a);
    border: 1px solid rgba(0, 229, 160, 0.28);
    border-radius: 50%;
    display: grid;
    place-items: center;
    color: var(--accent);
    flex-shrink: 0;
  }

  .ss-user-meta { flex: 1; min-width: 0; }

  .ss-user-name {
    font-size: 11px;
    font-weight: 600;
    color: var(--text);
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
    letter-spacing: 0.2px;
  }

  .ss-user-role {
    font-size: 8px;
    color: var(--text-muted);
    letter-spacing: 1.5px;
    margin-top: 2px;
  }

  .ss-logout-btn {
    background: none;
    border: 1px solid var(--border);
    color: var(--text-muted);
    width: 27px;
    height: 27px;
    border-radius: 5px;
    cursor: pointer;
    display: grid;
    place-items: center;
    transition: all 0.15s;
    flex-shrink: 0;
  }

  .ss-logout-btn:hover {
    border-color: var(--red);
    color: var(--red);
    background: var(--red-dim);
  }

  /* footer */
  .ss-footer {
    padding: 8px 16px 16px;
    font-size: 9px;
    color: var(--text-dim);
    display: flex;
    align-items: center;
    gap: 7px;
    letter-spacing: 0.5px;
  }

  .ss-status-dot {
    width: 6px;
    height: 6px;
    border-radius: 50%;
    background: var(--accent);
    box-shadow: 0 0 6px var(--accent);
    animation: ss-pulse 2.4s infinite;
    flex-shrink: 0;
  }

  @keyframes ss-pulse {
    0%, 100% { opacity: 1; box-shadow: 0 0 6px var(--accent); }
    50%       { opacity: 0.5; box-shadow: 0 0 2px var(--accent); }
  }

  /* ─── MAIN AREA ─── */
  .ss-main {
    flex: 1;
    display: flex;
    flex-direction: column;
    overflow: hidden;
    min-width: 0;
  }

  /* topbar */
  .ss-topbar {
    height: 52px;
    background: var(--surface);
    border-bottom: 1px solid var(--border);
    display: flex;
    align-items: center;
    justify-content: space-between;
    padding: 0 26px;
    flex-shrink: 0;
  }

  .ss-breadcrumb {
    display: flex;
    align-items: center;
    gap: 7px;
    font-size: 11px;
    color: var(--text-muted);
    letter-spacing: 0.3px;
  }

  .ss-breadcrumb-sep { color: var(--text-dim); }
  .ss-breadcrumb-active { color: var(--text); font-weight: 600; }

  .ss-topbar-chips {
    display: flex;
    align-items: center;
    gap: 8px;
  }

  .ss-chip {
    padding: 4px 10px;
    border-radius: 4px;
    font-size: 9px;
    font-weight: 700;
    letter-spacing: 1.2px;
    display: flex;
    align-items: center;
    gap: 5px;
    text-transform: uppercase;
  }

  .ss-chip-green {
    background: var(--accent-dim);
    color: var(--accent);
    border: 1px solid rgba(0, 229, 160, 0.22);
  }

  .ss-chip-amber {
    background: var(--amber-dim);
    color: var(--amber);
    border: 1px solid rgba(245, 166, 35, 0.22);
  }

  /* page content */
  .ss-page {
    flex: 1;
    overflow-y: auto;
    padding: 24px;
  }

  .ss-page::-webkit-scrollbar { width: 4px; }
  .ss-page::-webkit-scrollbar-track { background: transparent; }
  .ss-page::-webkit-scrollbar-thumb { background: var(--border2); border-radius: 2px; }

  /* ─── GENERIC CARD ─── */
  .ss-card {
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: var(--radius);
    overflow: hidden;
    animation: ss-up 0.35s ease both;
  }

  .ss-card-header {
    padding: 13px 18px;
    border-bottom: 1px solid var(--border);
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 10px;
  }

  .ss-card-title {
    font-size: 9px;
    font-weight: 700;
    letter-spacing: 2.5px;
    text-transform: uppercase;
    color: var(--text-muted);
    display: flex;
    align-items: center;
    gap: 8px;
  }

  .ss-card-title-icon {
    width: 18px;
    height: 18px;
    background: var(--accent-dim);
    border: 1px solid rgba(0, 229, 160, 0.18);
    border-radius: 4px;
    display: grid;
    place-items: center;
    color: var(--accent);
  }

  .ss-card-body { padding: 18px; }

  /* ─── SETTINGS PLACEHOLDER ─── */
  .ss-settings-placeholder {
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    gap: 14px;
    padding: 60px 20px;
    color: var(--text-muted);
    text-align: center;
  }

  .ss-settings-placeholder-icon {
    width: 52px;
    height: 52px;
    background: var(--surface2);
    border: 1px solid var(--border2);
    border-radius: 12px;
    display: grid;
    place-items: center;
    color: var(--text-dim);
  }

  .ss-settings-placeholder h2 {
    font-family: var(--font-display);
    font-size: 18px;
    font-weight: 700;
    color: var(--text);
  }

  .ss-settings-placeholder p {
    font-size: 11px;
    color: var(--text-muted);
    max-width: 280px;
    line-height: 1.7;
  }

  .ss-coming-soon-badge {
    display: inline-flex;
    align-items: center;
    gap: 6px;
    padding: 5px 12px;
    background: var(--amber-dim);
    border: 1px solid rgba(245, 166, 35, 0.25);
    border-radius: 4px;
    font-size: 9px;
    font-weight: 700;
    letter-spacing: 2px;
    color: var(--amber);
    text-transform: uppercase;
  }

  /* ─── ANIMATIONS ─── */
  @keyframes ss-up {
    from { opacity: 0; transform: translateY(10px); }
    to   { opacity: 1; transform: translateY(0); }
  }
`;

/* ─── Settings placeholder page ─── */
function SettingsPage() {
  return (
    <div className="ss-card">
      <div className="ss-card-header">
        <div className="ss-card-title">
          <div className="ss-card-title-icon">
            <Settings size={10} />
          </div>
          Configuration
        </div>
      </div>
      <div className="ss-settings-placeholder">
        <div className="ss-settings-placeholder-icon">
          <Settings size={22} />
        </div>
        <h2>Camera & Zone Setup</h2>
        <p>Configure camera feeds, define detection zones, and tune occupancy thresholds for each area.</p>
        <div className="ss-coming-soon-badge">⚡ Coming Soon</div>
      </div>
    </div>
  );
}

/* ─── Main App ─── */
function App() {
  const [user, setUser] = useState(null);
  const [currentPath, setCurrentPath] = useState('/');

  /* Inject global styles once */
  useEffect(() => {
    const id = 'ss-global-styles';
    if (!document.getElementById(id)) {
      const el = document.createElement('style');
      el.id = id;
      el.textContent = STYLES;
      document.head.appendChild(el);
    }
    return () => {
      const el = document.getElementById(id);
      if (el) el.remove();
    };
  }, []);

  /* Auth persistence */
  useEffect(() => {
    const stored = localStorage.getItem('user');
    if (stored) setUser(JSON.parse(stored));
  }, []);

  const handleLogin = (userData) => {
    setUser(userData);
    localStorage.setItem('user', JSON.stringify(userData));
  };

  const handleLogout = () => {
    setUser(null);
    localStorage.removeItem('user');
  };

  if (!user) {
    return <Login onLogin={handleLogin} />;
  }

  /* Derive page label for breadcrumb */
  const pageLabel =
    currentPath === '/' ? 'Live Dashboard' :
      currentPath === '/analytics' ? 'Analytics' :
        currentPath === '/settings' ? 'Configuration' : 'Page';

  return (
    <Router>
      <RouteWatcher onPathChange={setCurrentPath} />

      <div className="ss-layout">
        {/* ── SIDEBAR ── */}
        <aside className="ss-sidebar">
          {/* Brand */}
          <div className="ss-brand">
            <div className="ss-brand-icon">
              <Monitor size={18} />
            </div>
            <div>
              <div className="ss-brand-name">SeatSense AI</div>
              <div className="ss-brand-sub">OCCUPANCY DETECTION</div>
            </div>
          </div>

          <div className="ss-nav-label">Menu</div>

          {/* Navigation */}
          <nav className="ss-nav">
            <NavLink
              to="/"
              end
              className={({ isActive }) => `ss-nav-link${isActive ? ' active' : ''}`}
            >
              <span className="ss-nav-icon"><LayoutDashboard size={15} /></span>
              <span>Live Dashboard</span>
            </NavLink>

            <NavLink
              to="/analytics"
              className={({ isActive }) => `ss-nav-link${isActive ? ' active' : ''}`}
            >
              <span className="ss-nav-icon"><BarChart2 size={15} /></span>
              <span>Analytics</span>
            </NavLink>

            <NavLink
              to="/settings"
              className={({ isActive }) => `ss-nav-link${isActive ? ' active' : ''}`}
            >
              <span className="ss-nav-icon"><Settings size={15} /></span>
              <span>Configuration</span>
            </NavLink>
          </nav>

          <div className="ss-spacer" />
          <div className="ss-divider" />

          {/* User + Logout */}
          <div className="ss-user-section">
            <div className="ss-user-avatar">
              <User size={14} />
            </div>
            <div className="ss-user-meta">
              <div className="ss-user-name">{user.username}</div>
              <div className="ss-user-role">OPERATOR</div>
            </div>
            <button className="ss-logout-btn" onClick={handleLogout} title="Logout">
              <LogOut size={13} />
            </button>
          </div>

          {/* System status */}
          <div className="ss-footer">
            <span className="ss-status-dot" />
            ONLINE · v1.0.0
          </div>
        </aside>

        {/* ── MAIN ── */}
        <div className="ss-main">
          {/* Topbar */}
          <div className="ss-topbar">
            <div className="ss-breadcrumb">
              <span>SeatSense AI</span>
              <span className="ss-breadcrumb-sep">/</span>
              <span className="ss-breadcrumb-active">{pageLabel}</span>
            </div>
            <div className="ss-topbar-chips">
              <div className="ss-chip ss-chip-green">● Live Feed</div>
              <div className="ss-chip ss-chip-amber">⚡ 4 Cameras</div>
            </div>
          </div>

          {/* Pages */}
          <div className="ss-page">
            <Routes>
              <Route path="/" element={<LiveDashboard user={user} />} />
              <Route path="/analytics" element={<Analytics user={user} />} />
              <Route path="/settings" element={<SettingsPage />} />
            </Routes>
          </div>
        </div>
      </div>
    </Router>
  );
}

/* Helper: tracks current route for breadcrumb label */
import { useLocation } from 'react-router-dom';
function RouteWatcher({ onPathChange }) {
  const location = useLocation();
  useEffect(() => {
    onPathChange(location.pathname);
  }, [location.pathname, onPathChange]);
  return null;
}

export default App;
