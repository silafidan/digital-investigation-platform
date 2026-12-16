
import { useEffect, useState } from "react";
import {
    ClipboardList,
    RefreshCw,
    Search,
    ShieldCheck,
    Upload,
    Download,
    AlertTriangle,

} from "lucide-react";

import { apiRequest } from "./api";
import "./AuditTrail.css";

function AuditTrail() {
    const [logs, setLogs] = useState([]);
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState("");
    const [search, setSearch] = useState("");
    const [filter, setFilter] = useState("ALL");
    const [verifyingId, setVerifyingId] = useState(null);
    const [chainResults, setChainResults] = useState({});

    const fetchAuditLogs = async () => {
        try {
            setLoading(true);
            setError("");

            const data = await apiRequest("/evidences/audit-logs");
            setLogs(data);
        } catch (err) {
            setError(err.message || "Audit logs could not be loaded.");
        } finally {
            setLoading(false);
        }
    };

    const handleVerifyChain = async (evidenceId) => {
        try {
            setVerifyingId(evidenceId);

            const result = await apiRequest(
                `/evidences/${evidenceId}/verify-audit-chain`
            );

            setChainResults((prev) => ({
                ...prev,
                [evidenceId]: result,
            }));
        } catch (err) {
            setChainResults((prev) => ({
                ...prev,
                [evidenceId]: {
                    is_valid: false,
                    message: err.message || "Verification failed",
                },
            }));
        } finally {
            setVerifyingId(null);
        }
    };

    useEffect(() => {
        fetchAuditLogs();
    }, []);

    const filteredLogs = logs.filter((log) => {
        const matchesFilter =
            filter === "ALL" || log.action === filter;

        const searchText = search.toLowerCase();

        const matchesSearch =
            log.file_name?.toLowerCase().includes(searchText) ||
            log.action?.toLowerCase().includes(searchText) ||
            log.details?.toLowerCase().includes(searchText);

        return matchesFilter && matchesSearch;
    });

    const getActionIcon = (action) => {
        switch (action) {
            case "UPLOAD":
                return <Upload size={16} />;
            case "DOWNLOAD":
                return <Download size={16} />;
            case "VERIFY":
                return <ShieldCheck size={16} />;
            case "VERIFY_FAILED":
                return <AlertTriangle size={16} />;
            default:
                return <ClipboardList size={16} />;
        }
    };

    const formatDate = (date) => {
        return new Date(date).toLocaleString("tr-TR");
    };

    return (
        <div className="audit-page">
            <div className="audit-heading">
                <div>
                    <div className="audit-eyebrow">
                        <span /> SECURITY MONITORING
                    </div>
                    <h1>Audit Trail</h1>
                    <p>Track and review all evidence-related activities.</p>
                </div>

                <button
                    className="audit-refresh"
                    onClick={fetchAuditLogs}
                    disabled={loading}
                >
                    <RefreshCw size={16} />
                    Refresh
                </button>
            </div>

            <div className="audit-stats">
                <div className="audit-stat-card">
                    <span>Total Records</span>
                    <strong>{logs.length}</strong>
                </div>
                <div className="audit-stat-card">
                    <span>Uploads</span>
                    <strong>{logs.filter((log) => log.action === "UPLOAD").length}</strong>
                </div>
                <div className="audit-stat-card">
                    <span>Downloads</span>
                    <strong>{logs.filter((log) => log.action === "DOWNLOAD").length}</strong>
                </div>
                <div className="audit-stat-card">
                    <span>Verifications</span>
                    <strong>{logs.filter((log) => log.action === "VERIFY").length}</strong>
                </div>
            </div>

            <div className="audit-panel">
                <div className="audit-panel-heading">
                    <div>
                        <h3>Activity History</h3>
                        <p>Recorded evidence operations</p>
                    </div>

                    <div className="audit-search">
                        <Search size={16} />
                        <input
                            type="text"
                            placeholder="Search records..."
                            value={search}
                            onChange={(e) => setSearch(e.target.value)}
                        />
                    </div>
                </div>

                <div className="audit-filters">
                    {["ALL", "UPLOAD", "DOWNLOAD", "VERIFY", "VERIFY_FAILED"].map((item) => (
                        <button
                            key={item}
                            className={filter === item ? "active" : ""}
                            onClick={() => setFilter(item)}
                        >
                            {item === "VERIFY_FAILED" ? "FAILED" : item}
                        </button>
                    ))}
                </div>

                {loading ? (
                    <p className="audit-message">Loading audit records...</p>
                ) : error ? (
                    <p className="audit-message audit-error">{error}</p>
                ) : (
                    <div className="audit-table-wrapper">
                        <table className="audit-table">
                            <thead>
                                <tr>
                                    <th>Activity</th>
                                    <th>Evidence</th>
                                    <th>Investigation</th>
                                    <th>User</th>
                                    <th>IP Address</th>
                                    <th>Date</th>
                                    <th>Integrity</th>
                                </tr>
                            </thead>
                            <tbody>
                                {filteredLogs.length === 0 ? (
                                    <tr>
                                        <td colSpan="7">No records found.</td>
                                    </tr>
                                ) : (
                                    filteredLogs.map((log) => (
                                        <tr key={log.id}>
                                            <td>
                                                <span className={`audit-action ${log.action.toLowerCase()}`}>
                                                    {getActionIcon(log.action)}
                                                    {log.action}
                                                </span>
                                            </td>
                                            <td>
                                                <strong>{log.file_name}</strong>
                                                <small>{log.details}</small>
                                            </td>
                                            <td>#{log.investigation_id}</td>
                                            <td>User #{log.user_id}</td>
                                            <td>{log.ip_address || "—"}</td>
                                            <td>{formatDate(log.created_at)}</td>
                                            <td>
                                                {chainResults[log.evidence_id] ? (
                                                    <span
                                                        className={
                                                            chainResults[log.evidence_id].is_valid
                                                                ? "chain-valid"
                                                                : "chain-invalid"
                                                        }
                                                    >
                                                        {chainResults[log.evidence_id].is_valid
                                                            ? "Chain Verified"
                                                            : "Chain Invalid"}
                                                    </span>
                                                ) : (
                                                    <button
                                                        className="verify-chain-button"
                                                        onClick={() => handleVerifyChain(log.evidence_id)}
                                                        disabled={verifyingId === log.evidence_id}
                                                    >
                                                        {verifyingId === log.evidence_id
                                                            ? "Checking..."
                                                            : "Verify Chain"}
                                                    </button>
                                                )}
                                            </td>
                                        </tr>
                                    ))
                                )}
                            </tbody>
                        </table>
                    </div>
                )}
            </div>
        </div>
    );
}

export default AuditTrail;
