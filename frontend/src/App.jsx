
import {
  LayoutDashboard,
  FolderSearch,
  Files,
  Users,
  ShieldCheck,
  ClipboardList,
  ChartNoAxesCombined,
  Settings,
  Search,
  Bell,
  ChevronDown,
  Upload,
  ArrowUpRight,
  Clock3,
  FileCheck2,
  Activity,
  Menu,
} from "lucide-react";

import "./App.css";



const activities = [
  { title: "Evidence integrity verified", detail: "INV-2026-001 · evidence_04.jpeg", time: "10 minutes ago", icon: ShieldCheck },
  { title: "New evidence uploaded", detail: "INV-2026-002 · network_log.pdf", time: "35 minutes ago", icon: Upload },
  { title: "Audit chain verified", detail: "INV-2026-003 · 12 records checked", time: "1 hour ago", icon: FileCheck2 },
  { title: "Investigation created", detail: "INV-2026-004 · Network intrusion", time: "3 hours ago", icon: FolderSearch },
];

const navigation = [
  { label: "Dashboard", icon: LayoutDashboard, active: true },
  { label: "Investigations", icon: FolderSearch },
  { label: "Evidence Management", icon: Files },
  { label: "Audit Trail", icon: ClipboardList },
  { label: "Verification", icon: ShieldCheck },
  { label: "Users", icon: Users },
  { label: "Analytics", icon: ChartNoAxesCombined },
];



import { useEffect, useState } from "react";
import Login from "./Login";
import { apiRequest, login } from "./api";
import EvidenceManagement from "./EvidenceManagement";
import AuditTrail from "./AuditTrail";

function App() {
  const [user, setUser] = useState(null);
  const [authLoading, setAuthLoading] = useState(
    () => Boolean(localStorage.getItem("access_token"))
  );
  const [investigations, setInvestigations] = useState([]);
  const [investigationsLoading, setInvestigationsLoading] = useState(false);
  const [investigationsError, setInvestigationsError] = useState("");
  const [evidences, setEvidences] = useState([]);
  const [evidencesLoading, setEvidencesLoading] = useState(false);
  const [evidencesError, setEvidencesError] = useState("");
  const [activePage, setActivePage] = useState("Dashboard");

  const [statistics, setStatistics] = useState({
    total: 0,
    verified: 0,
    pending: 0,
    failed: 0,
  });



  useEffect(() => {
    const token = localStorage.getItem("access_token");

    if (!token) {
      return;
    }

    apiRequest("/auth/me")
      .then((userData) => {
        setUser(userData);
      })
      .catch(() => {
        localStorage.removeItem("access_token");
      })
      .finally(() => {
        setAuthLoading(false);
      });
  }, []);

  useEffect(() => {
    if (!user) return;

    let cancelled = false;

    async function fetchInvestigations() {
      setInvestigationsLoading(true);
      setInvestigationsError("");

      try {
        const data = await apiRequest("/investigations/");
        console.log("Investigation API response:", data);

        if (!cancelled) {
          setInvestigations(data);
        }
      } catch (error) {
        if (!cancelled) {
          setInvestigationsError(error.message);
        }
      } finally {
        if (!cancelled) {
          setInvestigationsLoading(false);
        }
      }
    }

    fetchInvestigations();

    return () => {
      cancelled = true;
    };
  }, [user]);

  useEffect(() => {
    if (!user) return;

    let cancelled = false;

    async function fetchEvidences() {
      setEvidencesLoading(true);
      setEvidencesError("");

      try {
        const data = await apiRequest("/evidences/");

        if (!cancelled) {
          setEvidences(data);
        }
      } catch (error) {
        if (!cancelled) {
          setEvidencesError(error.message);
        }
      } finally {
        if (!cancelled) {
          setEvidencesLoading(false);
        }
      }
    }

    fetchEvidences();

    return () => {
      cancelled = true;
    };
  }, [user]);



  useEffect(() => {
    if (!user) return;

    let cancelled = false;

    async function fetchStatistics() {
      try {
        const data = await apiRequest("/evidences/statistics/");

        if (!cancelled) {
          setStatistics(data);
        }
      } catch (error) {
        console.error("Statistics error:", error);
      }
    }

    fetchStatistics();

    return () => {
      cancelled = true;
    };
  }, [user]);

  // Giriş işlemi
  async function handleLogin(email, password) {
    await login(email, password);

    try {
      const userData = await apiRequest("/auth/me");
      setUser(userData);
    } catch (error) {
      localStorage.removeItem("access_token");
      throw error;
    }
  }

  // Çıkış işlemi
  function handleLogout() {
    localStorage.removeItem("access_token");
    setUser(null);
  }

  if (authLoading) {
    return <div className="auth-loading">Loading...</div>;
  }

  if (!user) {
    return <Login onLogin={handleLogin} />;
  }

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div className="brand">
          <div className="brand-icon"><ShieldCheck size={27} /></div>
          <div>
            <h2>DIGITAL EVIDENCE</h2>
            <span>INVESTIGATION PLATFORM</span>
          </div>
        </div>

        <div className="nav-label">WORKSPACE</div>
        <nav className="navigation">
          {navigation.map((item) => {
            const Icon = item.icon;

            return (
              <button
                key={item.label}
                type="button"
                className={`nav-item ${activePage === item.label ? "active" : ""}`}
                onClick={() => setActivePage(item.label)}
              >
                <Icon size={18} />
                <span>{item.label}</span>
              </button>
            );
          })}
        </nav>

        <div className="sidebar-bottom">
          <a href="#" className="nav-item"><Settings size={18} /><span>Settings</span></a>
          <div className="user-profile">
            <div className="avatar">
              {user.email?.charAt(0).toUpperCase()}
            </div>
            <div>
              <strong>{user.email}</strong>
              <span>{user.role}</span>
            </div>
            <button onClick={handleLogout} title="Sign out">
              Sign out
            </button>
          </div>
        </div>
      </aside>

      <main className="main-content">
        <header className="topbar">
          <button className="mobile-menu"><Menu size={21} /></button>
          <div className="breadcrumb">Workspace <span>/</span> <strong>Dashboard</strong></div>
          <div className="top-actions">
            <button className="icon-button"><Search size={19} /></button>
            <button className="icon-button notification"><Bell size={19} /><i /></button>
            <div className="top-user"><div className="avatar">AD</div><ChevronDown size={15} /></div>
          </div>
        </header>

        <div className="page-content">
          {activePage === "Evidence Management" ? (
            <EvidenceManagement
              evidences={evidences}
              investigations={investigations}
              loading={evidencesLoading}
              error={evidencesError}
              onRefresh={async () => {
                try {
                  setEvidencesLoading(true);
                  setEvidencesError("");
                  const data = await apiRequest("/evidences/");
                  setEvidences(data);
                } catch (error) {
                  setEvidencesError(error.message);
                } finally {
                  setEvidencesLoading(false);
                }
              }}
            />
          ) : activePage === "Audit Trail" ? (
            <AuditTrail />
          ) : (
            <>
              <section className="welcome-section">
                <div>
                  <div className="eyebrow"><span className="online-dot" /> SYSTEM OVERVIEW</div>
                  <h1>Good evening, {user.email}</h1>
                  <p>Here is what's happening with your investigations today.</p>
                </div>
                <button className="primary-button"><Upload size={17} /> Upload Evidence</button>
              </section>

              <section className="stats-grid">
                <div className="stat-card">
                  <div className="stat-top"><span>Total Investigations</span><FolderSearch size={19} /></div>
                  <div className="stat-value">{investigations.length}</div>
                  <div className="stat-footer"><span className="stat-positive"><ArrowUpRight size={14} /> 8.2%</span> from last month</div>
                  <div className="stat-decoration purple" />
                </div>
                <div className="stat-card">
                  <div className="stat-top"><span>Total Evidence Files</span><Files size={19} /></div>
                  <div className="stat-value">
                    {evidencesLoading ? "..." : evidences.length}
                  </div>
                  <div className="stat-footer">
                    <span className="stat-neutral">
                      {evidencesError || "Registered evidence files"}
                    </span>
                  </div>
                  <div className="stat-decoration cyan" />
                </div>
                <div className="stat-card">
                  <div className="stat-top"><span>Verified Evidence</span><ShieldCheck size={19} /></div>
                  <div className="stat-value">{statistics.verified}</div>
                  <div className="stat-footer"><span className="stat-positive"><ArrowUpRight size={14} /> 98.4%</span> integrity rate</div>
                  <div className="stat-decoration green" />
                </div>
                <div className="stat-card">
                  <div className="stat-top"><span>Pending Verification</span><Clock3 size={19} /></div>
                  <div className="stat-value">{statistics.pending}</div>
                  <div className="stat-footer"><span className="stat-neutral">Requires attention</span></div>
                  <div className="stat-decoration orange" />
                </div>
              </section>

              <section className="dashboard-grid">
                <div className="panel investigations-panel">
                  <div className="panel-heading">
                    <div><h3>Recent Investigations</h3><p>Monitor your latest investigation cases</p></div>
                    <button className="text-button">View all <ArrowUpRight size={15} /></button>
                  </div>
                  <div className="table-wrapper">
                    <table>
                      <thead><tr><th>Case ID</th><th>Investigation</th><th>Created</th><th>Evidence</th><th>Status</th></tr></thead>
                      <tbody>
                        {investigationsLoading ? (
                          <tr>
                            <td colSpan="5">Loading investigations...</td>
                          </tr>
                        ) : investigationsError ? (
                          <tr>
                            <td colSpan="5">{investigationsError}</td>
                          </tr>
                        ) : investigations.length === 0 ? (
                          <tr>
                            <td colSpan="5">No investigations found.</td>
                          </tr>
                        ) : (
                          investigations.map((item) => (
                            <tr key={item.id}>
                              <td className="case-id">
                                INV-{new Date(item.created_at).getFullYear()}-
                                {String(item.id).padStart(3, "0")}
                              </td>
                              <td>{item.title}</td>
                              <td>
                                {new Date(item.created_at).toLocaleDateString("en-GB", {
                                  day: "2-digit",
                                  month: "short",
                                  year: "numeric",
                                })}
                              </td>
                              <td>
                                {evidences.filter(
                                  (evidence) => evidence.investigation_id === item.id
                                ).length} files
                              </td>
                              <td>
                                <span className={`status ${item.status.replace("_", "-")}`}>
                                  {item.status.replace("_", " ")}
                                </span>
                              </td>
                            </tr>
                          ))
                        )}
                      </tbody>
                    </table>
                  </div>
                </div>

                <div className="panel activity-panel">
                  <div className="panel-heading">
                    <div><h3>Recent Activities</h3><p>Latest evidence operations</p></div>
                    <button className="more-button">•••</button>
                  </div>
                  <div className="activity-list">
                    {activities.map((activity, index) => {
                      const Icon = activity.icon;
                      return (
                        <div className="activity-item" key={index}>
                          <div className="activity-icon"><Icon size={17} /></div>
                          <div className="activity-info"><strong>{activity.title}</strong><span>{activity.detail}</span><small>{activity.time}</small></div>
                        </div>
                      );
                    })}
                  </div>
                </div>
              </section>

              <section className="bottom-grid">
                <div className="panel verification-panel">
                  <div className="panel-heading">
                    <div><h3>Evidence Integrity</h3><p>SHA-256 verification overview</p></div>
                    <ShieldCheck size={20} className="heading-icon" />
                  </div>
                  <div className="integrity-content">
                    <div
                      className="donut-chart"
                      style={{
                        background: `conic-gradient(
        #36c98f 0% ${statistics.total
                            ? (statistics.verified / statistics.total) * 100
                            : 0
                          }%,
        #e9a34b 0% ${statistics.total
                            ? ((statistics.verified + statistics.pending) /
                              statistics.total) * 100
                            : 0
                          }%,
        #e45d68 0% 100%
      )`,
                      }}
                    >
                      <div>
                        <strong>
                          {statistics.total
                            ? ((statistics.verified / statistics.total) * 100).toFixed(1)
                            : "0.0"}%
                        </strong>
                        <span>Verified</span>
                      </div>
                    </div>

                    <div className="integrity-legend">
                      <div><i className="legend-green" /> Verified <strong>{statistics.verified}</strong></div>
                      <div><i className="legend-orange" /> Pending <strong>{statistics.pending}</strong></div>
                      <div><i className="legend-red" /> Failed <strong>{statistics.failed}</strong></div>
                    </div>
                  </div>
                </div>

                <div className="panel system-panel">
                  <div className="panel-heading"><div><h3>System Status</h3><p>Platform service health</p></div><Activity size={20} className="heading-icon" /></div>
                  <div className="service-row"><span><i className="service-dot" /> FastAPI Backend</span><strong>Operational</strong></div>
                  <div className="service-row"><span><i className="service-dot" /> PostgreSQL Database</span><strong>Operational</strong></div>
                  <div className="service-row"><span><i className="service-dot" /> MinIO Storage</span><strong>Operational</strong></div>
                </div>
              </section>

              <footer className="dashboard-footer">
                DIGITAL EVIDENCE INVESTIGATION PLATFORM
                <span>SECURE · TRACEABLE · VERIFIED</span>
              </footer>
            </>
          )}
        </div>
      </main>
    </div>

  );
}

export default App;
