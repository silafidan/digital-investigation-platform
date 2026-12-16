
import { useState, useEffect } from "react";
import {
    Files,
    Search,
    FileText,
    Image,
    File,
    RefreshCw,
} from "lucide-react";
import { apiRequest } from "./api";
import "./EvidenceManagement.css";

function formatSize(bytes) {
    if (bytes < 1024) return `${bytes} B`;
    if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
    return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
}

function formatDate(date) {
    return new Date(date).toLocaleDateString("tr-TR", {
        day: "2-digit",
        month: "short",
        year: "numeric",
    });
}

function getFileIcon(type) {
    if (type?.startsWith("image/")) return Image;
    if (type?.includes("pdf") || type?.startsWith("text/")) return FileText;
    return File;
}

function EvidenceManagement({
    evidences,
    investigations,
    loading,
    error,
    onRefresh
}) {
    const [search, setSearch] = useState("");
    const [selectedInvestigation, setSelectedInvestigation] = useState("");
    const [selectedFile, setSelectedFile] = useState(null);
    const [evidenceType, setEvidenceType] = useState("");
    const [source, setSource] = useState("");
    const [description, setDescription] = useState("");
    const [acquiredAt, setAcquiredAt] = useState("");
    const [uploading, setUploading] = useState(false);
    const [uploadError, setUploadError] = useState("");
    const [uploadSuccess, setUploadSuccess] = useState("");
    const [verifyingId, setVerifyingId] = useState(null);
    const [verificationResults, setVerificationResults] = useState({});
    const [actionError, setActionError] = useState("");
    const [selectedEvidence, setSelectedEvidence] = useState(null);
    const [detailsLoading, setDetailsLoading] = useState(false);
    const [detailsError, setDetailsError] = useState("");
    const [custodyRecords, setCustodyRecords] = useState([]);
    const [custodyLoading, setCustodyLoading] = useState(false);
    const [custodyError, setCustodyError] = useState("");
    const [selectedCustodian, setSelectedCustodian] = useState("");
    const [custodyNotes, setCustodyNotes] = useState("");
    const [custodySubmitting, setCustodySubmitting] = useState(false);
    const [custodySubmitError, setCustodySubmitError] = useState("");
    const [custodySubmitSuccess, setCustodySubmitSuccess] = useState("");
    const [users, setUsers] = useState([]);
    const [usersLoading, setUsersLoading] = useState(false);
    const [usersError, setUsersError] = useState("");


    const handleCustodyTransfer = async (event) => {
        event.preventDefault();

        if (!selectedCustodian) {
            setCustodySubmitError("Please select a recipient.");
            return;
        }

        try {
            setCustodySubmitting(true);
            setCustodySubmitError("");
            setCustodySubmitSuccess("");

            await apiRequest(`/evidences/${selectedEvidence.id}/custody`, {
                method: "POST",
                body: JSON.stringify({
                    action: "TRANSFERRED",
                    to_user_id: Number(selectedCustodian),
                    notes: custodyNotes.trim() || null,
                }),
            });

            const records = await apiRequest(
                `/evidences/${selectedEvidence.id}/custody`
            );

            setCustodyRecords(records);
            setSelectedCustodian("");
            setCustodyNotes("");
            setCustodySubmitSuccess("Evidence transferred successfully.");
        } catch (error) {
            setCustodySubmitError(error.message);
        } finally {
            setCustodySubmitting(false);
        }
    };


    const handleDownload = async (item) => {
        try {
            setActionError("");

            const token = localStorage.getItem("access_token");

            const response = await fetch(
                `http://127.0.0.1:8000/evidences/${item.id}/download`,
                {
                    headers: {
                        Authorization: `Bearer ${token}`,
                    },
                }
            );

            if (!response.ok) {
                throw new Error("File download failed.");
            }

            const blob = await response.blob();
            const url = window.URL.createObjectURL(blob);

            const link = document.createElement("a");
            link.href = url;
            link.download = item.file_name;

            document.body.appendChild(link);
            link.click();
            link.remove();

            window.URL.revokeObjectURL(url);

        } catch (error) {
            setActionError(error.message);
        }
    };

    const handleReportDownload = async (item) => {
        try {
            setActionError("");

            const token = localStorage.getItem("access_token");

            const response = await fetch(
                `http://127.0.0.1:8000/evidences/${item.id}/report`,
                {
                    headers: {
                        Authorization: `Bearer ${token}`,
                    },
                }
            );

            if (!response.ok) {
                throw new Error("PDF report download failed.");
            }

            const blob = await response.blob();
            const url = window.URL.createObjectURL(blob);

            const link = document.createElement("a");
            link.href = url;
            link.download = `evidence_report_${item.id}.pdf`;

            document.body.appendChild(link);
            link.click();
            link.remove();

            window.URL.revokeObjectURL(url);

        } catch (error) {
            setActionError(error.message);
        }
    };

    useEffect(() => {
        const fetchUsers = async () => {
            try {
                setUsersLoading(true);
                setUsersError("");

                const data = await apiRequest("/users/");
                setUsers(data);
            } catch (error) {
                setUsersError(error.message);
            } finally {
                setUsersLoading(false);
            }
        };

        fetchUsers();
    }, []);

    const handleVerify = async (item) => {
        try {
            setVerifyingId(item.id);
            setActionError("");

            const result = await apiRequest(
                `/evidences/${item.id}/verify`,
                {
                    method: "POST",
                }
            );

            setVerificationResults((prev) => ({
                ...prev,
                [item.id]: result,
            }));

        } catch (error) {
            setActionError(error.message);
        } finally {
            setVerifyingId(null);
        }
    };

    const handleDetails = async (item) => {
        try {
            setDetailsLoading(true);
            setCustodyLoading(true);

            setDetailsError("");
            setCustodyError("");

            setSelectedEvidence(null);
            setCustodyRecords([]);

            // Delil detaylarını getir
            try {
                const data = await apiRequest(`/evidences/${item.id}`);
                setSelectedEvidence(data);
            } catch (error) {
                setDetailsError(error.message);
            } finally {
                setDetailsLoading(false);
            }

            // Chain of Custody geçmişini getir
            try {
                const records = await apiRequest(
                    `/evidences/${item.id}/custody`
                );
                console.log("Evidence ID:", item.id);
                console.log("Custody records:", records);
                setCustodyRecords(records);
            } catch (error) {
                setCustodyError(error.message);
            } finally {
                setCustodyLoading(false);
            }

        } catch (error) {
            setDetailsError(error.message);
            setDetailsLoading(false);
            setCustodyLoading(false);
        }
    };
    const filteredEvidences = evidences.filter((item) =>
        item.file_name.toLowerCase().includes(search.toLowerCase())
    );

    return (
        <div className="evidence-page">
            {actionError && (
                <div className="error-message" role="alert">
                    {actionError}
                </div>
            )}
            <div className="evidence-page-heading">
                <div>
                    <div className="evidence-eyebrow">
                        <span className="online-dot" /> EVIDENCE WORKSPACE
                    </div>
                    <h1>Evidence Management</h1>
                    <p>Manage and review your digital evidence files.</p>
                </div>

                <button className="evidence-refresh" onClick={onRefresh}>
                    <RefreshCw size={16} />
                    Refresh
                </button>
            </div>

            <div className="evidence-summary">
                <div>
                    <Files size={21} />
                    <span>Total Evidence Files</span>
                    <strong>{loading ? "..." : evidences.length}</strong>
                </div>
            </div>

            <div className="evidence-panel">

                <div className="evidence-upload">
                    <div className="upload-heading">
                        <div className="upload-icon">
                            <Files size={22} />
                        </div>
                        <div>
                            <h3>Import Evidence</h3>
                            <p>Select an investigation and upload a digital evidence file.</p>
                        </div>
                    </div>

                    <div className="upload-controls">
                        <select
                            value={selectedInvestigation}
                            onChange={(e) => setSelectedInvestigation(e.target.value)}
                        >
                            <option value="">Select Investigation</option>
                            {investigations.map((item) => (
                                <option key={item.id} value={item.id}>
                                    {item.title}
                                </option>
                            ))}
                        </select>

                        <label className="file-select">
                            <input
                                id="evidence-file-input"
                                type="file"
                                onChange={(e) => {
                                    setSelectedFile(e.target.files[0] || null);
                                    setUploadError("");
                                    setUploadSuccess("");
                                }}
                            />
                            <Files size={17} />
                            Choose File
                        </label>

                        <span className="selected-file">
                            {selectedFile ? selectedFile.name : "No file selected"}
                        </span>
                    </div>
                    <div className="metadata-fields" style={{ flexBasis: "100%", width: "100%" }}>
                        <label>
                            Evidence Type
                            <select
                                value={evidenceType}
                                onChange={(e) => setEvidenceType(e.target.value)}
                            >
                                <option value="">Select Type</option>
                                <option value="image">Image</option>
                                <option value="video">Video</option>
                                <option value="document">Document</option>
                                <option value="audio">Audio</option>
                                <option value="other">Other</option>
                            </select>
                        </label>

                        <label>
                            Source
                            <input
                                type="text"
                                value={source}
                                onChange={(e) => setSource(e.target.value)}
                                placeholder="e.g. Mobile phone, email, external drive"
                            />
                        </label>

                        <label>
                            Description
                            <textarea
                                value={description}
                                onChange={(e) => setDescription(e.target.value)}
                                placeholder="Brief description of the evidence"
                            />
                        </label>

                        <label>
                            Acquisition Date
                            <input
                                type="datetime-local"
                                value={acquiredAt}
                                onChange={(e) => setAcquiredAt(e.target.value)}
                            />
                        </label>
                    </div>




                    <button
                        type="button"
                        className="upload-button"
                        disabled={!selectedInvestigation || !selectedFile || uploading}
                        onClick={async () => {
                            try {
                                setUploading(true);
                                setUploadError("");
                                setUploadSuccess("");

                                const formData = new FormData();
                                formData.append("file", selectedFile);
                                formData.append("evidence_type", evidenceType);
                                formData.append("source", source);
                                formData.append("description", description);
                                if (acquiredAt) {
                                    formData.append("acquired_at", acquiredAt);
                                }

                                await apiRequest(
                                    `/evidences/upload/${selectedInvestigation}`,
                                    {
                                        method: "POST",
                                        body: formData,
                                    }
                                );

                                setUploadSuccess("Evidence uploaded successfully.");
                                setSelectedFile(null);
                                setEvidenceType("");
                                setSource("");
                                setDescription("");
                                setAcquiredAt("");
                                document.getElementById("evidence-file-input").value = "";
                                await onRefresh();
                            } catch (error) {
                                setUploadError(error.message);
                            } finally {
                                setUploading(false);
                            }
                        }}
                    >
                        {uploading ? "Uploading..." : "Import Evidence"}
                    </button>


                    {uploadError && <p className="evidence-error">{uploadError}</p>}
                    {uploadSuccess && <p className="evidence-success">{uploadSuccess}</p>}
                </div>
                <div className="evidence-toolbar">
                    <div>
                        <h3>All Evidence Files</h3>
                        <p>Files registered in your investigations</p>
                    </div>

                    <div className="evidence-search">
                        <Search size={17} />
                        <input
                            type="text"
                            placeholder="Search evidence..."
                            value={search}
                            onChange={(e) => setSearch(e.target.value)}
                        />
                    </div>
                </div>

                {error && <p className="evidence-error">{error}</p>}

                <div className="evidence-table-wrapper">
                    <table>
                        <thead>
                            <tr>
                                <th>File Name</th>
                                <th>Investigation ID</th>
                                <th>File Size</th>
                                <th>Uploaded At</th>
                                <th>SHA-256</th>
                                <th>Actions</th>
                            </tr>

                        </thead>

                        <tbody>
                            {loading ? (
                                <tr>
                                    <td colSpan="5">Loading evidence files...</td>
                                </tr>
                            ) : filteredEvidences.length === 0 ? (
                                <tr>
                                    <td colSpan="5">No evidence files found.</td>
                                </tr>
                            ) : (
                                filteredEvidences.map((item) => {
                                    const Icon = getFileIcon(item.content_type);

                                    return (
                                        <tr key={item.id}>
                                            <td>
                                                <div className="evidence-file-name">
                                                    <span className="evidence-file-icon">
                                                        <Icon size={18} />
                                                    </span>
                                                    <span>{item.file_name}</span>
                                                </div>
                                            </td>
                                            <td>INV-{String(item.investigation_id).padStart(3, "0")}</td>
                                            <td>{formatSize(item.file_size)}</td>
                                            <td>{formatDate(item.uploaded_at)}</td>
                                            <td>
                                                <span className="evidence-hash">
                                                    {item.sha256_hash.slice(0, 12)}...
                                                </span>
                                            </td>
                                            <td className="evidence-actions">
                                                <button
                                                    type="button"
                                                    onClick={() => handleDownload(item)}
                                                >
                                                    Download
                                                </button>

                                                <button
                                                    type="button"
                                                    onClick={() => handleReportDownload(item)}
                                                >
                                                    PDF Report
                                                </button>

                                                <button
                                                    type="button"
                                                    disabled={verifyingId === item.id}
                                                    onClick={() => handleVerify(item)}
                                                >
                                                    {verifyingId === item.id ? "Verifying..." : "Verify"}
                                                </button>

                                                <button
                                                    type="button"
                                                    onClick={() =>
                                                        handleDetails(item)
                                                    }
                                                >
                                                    Details
                                                </button>

                                                {verificationResults[item.id] && (
                                                    <span
                                                        className={
                                                            verificationResults[item.id].is_valid
                                                                ? "verify-valid"
                                                                : "verify-failed"
                                                        }
                                                    >
                                                        {verificationResults[item.id].is_valid
                                                            ? "Integrity Valid"
                                                            : "Compromised"}
                                                    </span>
                                                )}
                                            </td>

                                        </tr>
                                    );
                                })
                            )}
                        </tbody>
                    </table>
                </div>

            </div>

            {
                (detailsLoading || detailsError || selectedEvidence) && (
                    <div className="evidence-modal-overlay">
                        <div className="evidence-modal">
                            <div className="evidence-modal-header">
                                <div>
                                    <h2>Evidence Details</h2>
                                    {selectedEvidence && (
                                        <p className="evidence-id">
                                            Evidence ID: {selectedEvidence.id}
                                        </p>
                                    )}
                                </div>

                                <button
                                    type="button"
                                    onClick={() => {
                                        setSelectedEvidence(null);
                                        setDetailsError("");
                                    }}
                                >
                                    ×
                                </button>
                            </div>

                            {detailsLoading && <p>Loading details...</p>}

                            {detailsError && (
                                <p className="evidence-error">{detailsError}</p>
                            )}

                            {selectedEvidence && (
                                <div className="evidence-details-list">
                                    <div>
                                        <span>File Name</span>
                                        <strong>{selectedEvidence.file_name}</strong>
                                    </div>

                                    <div>
                                        <span>Investigation ID</span>
                                        <strong>{selectedEvidence.investigation_id}</strong>
                                    </div>

                                    <div>
                                        <span>File Size</span>
                                        <strong>{formatSize(selectedEvidence.file_size)}</strong>
                                    </div>

                                    <div>
                                        <span>Content Type</span>
                                        <strong>{selectedEvidence.content_type || "Unknown"}</strong>
                                    </div>

                                    <div>
                                        <span>Evidence Type</span>
                                        <strong>{selectedEvidence.evidence_type || "Unknown"}</strong>
                                    </div>

                                    <div>
                                        <span>Source</span>
                                        <strong>{selectedEvidence.source || "Unknown"}</strong>
                                    </div>

                                    <div>
                                        <span>Description</span>
                                        <strong>{selectedEvidence.description || "Unknown"}</strong>
                                    </div>

                                    <div>
                                        <span>Acquisition Date</span>
                                        <strong>
                                            {selectedEvidence.acquired_at
                                                ? formatDate(selectedEvidence.acquired_at)
                                                : "Unknown"}
                                        </strong>
                                    </div>

                                    <div>
                                        <span>Uploaded At</span>
                                        <strong>{formatDate(selectedEvidence.uploaded_at)}</strong>
                                    </div>

                                    <div>
                                        <span>SHA-256</span>
                                        <strong className="detail-hash">
                                            {selectedEvidence.sha256_hash}
                                        </strong>
                                    </div>
                                </div>
                            )}
                            {selectedEvidence && (
                                <section className="custody-section">
                                    <h3>Chain of Custody</h3>

                                    {custodyLoading && <p>Loading custody history...</p>}

                                    {custodyError && (
                                        <p className="evidence-error">{custodyError}</p>
                                    )}

                                    {!custodyLoading && !custodyError && custodyRecords.length === 0 && (
                                        <p>No custody records yet.</p>
                                    )}

                                    {!custodyLoading && custodyRecords.length > 0 && (
                                        <div className="custody-list">
                                            {custodyRecords.map((record) => (
                                                <div className="custody-record" key={record.id}>
                                                    <div>
                                                        <span>Action</span>
                                                        <strong className={`custody-action custody-action-${record.action.toLowerCase()}`}>
                                                            {record.action}
                                                        </strong>
                                                    </div>

                                                    <div>
                                                        <span>Previous Custodian</span>
                                                        <strong>
                                                            {record.from_user_id == null
                                                                ? "Initial custody"
                                                                : users.find((user) => user.id === record.from_user_id)?.email
                                                                ?? `User #${record.from_user_id}`}
                                                        </strong>
                                                    </div>

                                                    <div>
                                                        <span>New Custodian</span>
                                                        <strong>
                                                            {users.find((user) => user.id === record.to_user_id)?.email
                                                                ?? `User #${record.to_user_id}`}
                                                        </strong>
                                                    </div>

                                                    <div>
                                                        <span>Recorded By</span>
                                                        <strong>
                                                            {users.find((user) => user.id === record.created_by)?.email
                                                                ?? `User #${record.created_by}`}
                                                        </strong>
                                                    </div>

                                                    <div>
                                                        <span>Date</span>
                                                        <strong>
                                                            {new Date(record.created_at).toLocaleString("tr-TR")}
                                                        </strong>
                                                    </div>

                                                    {record.notes && (
                                                        <div className="custody-notes">
                                                            <span>Notes</span>
                                                            <strong>{record.notes}</strong>
                                                        </div>
                                                    )}
                                                </div>
                                            ))}
                                        </div>
                                    )}
                                    <div className="custody-transfer-form">
                                        <h3>Transfer Evidence</h3>
                                        <p>Select the investigator who will receive this evidence.</p>

                                        <form onSubmit={handleCustodyTransfer}>
                                            <label htmlFor="custody-recipient">New Custodian</label>

                                            <select
                                                id="custody-recipient"
                                                value={selectedCustodian}
                                                onChange={(e) => setSelectedCustodian(e.target.value)}
                                                disabled={custodySubmitting || usersLoading}
                                                required
                                            >
                                                <option value="">Select a user</option>
                                                {users
                                                    .filter((user) => {
                                                        const currentCustodian =
                                                            custodyRecords[custodyRecords.length - 1]?.to_user_id;

                                                        return user.id !== currentCustodian;
                                                    })
                                                    .map((user) => (
                                                        <option key={user.id} value={user.id}>
                                                            {user.email}
                                                        </option>
                                                    ))}
                                            </select>

                                            <label htmlFor="custody-notes">Notes (optional)</label>

                                            <textarea
                                                id="custody-notes"
                                                value={custodyNotes}
                                                onChange={(e) => setCustodyNotes(e.target.value)}
                                                placeholder="Enter transfer notes..."
                                                rows={3}
                                                disabled={custodySubmitting}
                                            />

                                            {usersError && <p className="error-message">{usersError}</p>}
                                            {custodySubmitError && (
                                                <p className="error-message">{custodySubmitError}</p>
                                            )}
                                            {custodySubmitSuccess && (
                                                <p className="success-message">{custodySubmitSuccess}</p>
                                            )}

                                            <button type="submit" disabled={custodySubmitting || usersLoading}>
                                                {custodySubmitting ? "Transferring..." : "Transfer Evidence"}
                                            </button>
                                        </form>
                                    </div>


                                </section>
                            )}



                        </div>
                    </div>
                )
            }

        </div >
    );
}

export default EvidenceManagement;
