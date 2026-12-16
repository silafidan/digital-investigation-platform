
import { useState } from "react";
import { ShieldCheck, Lock, Mail, ArrowRight } from "lucide-react";
import "./Login.css";

function Login({ onLogin }) {
    const [email, setEmail] = useState("");
    const [password, setPassword] = useState("");
    const [error, setError] = useState("");
    const [loading, setLoading] = useState(false);

    async function handleSubmit(event) {
        event.preventDefault();
        setError("");
        setLoading(true);

        try {
            await onLogin(email, password);
        } catch (err) {
            setError(err.message || "Giriş başarısız.");
        } finally {
            setLoading(false);
        }
    }

    return (
        <div className="login-page">
            <div className="login-card">
                <div className="login-brand-icon">
                    <ShieldCheck size={34} />
                </div>

                <h1>Digital Evidence</h1>
                <p className="login-subtitle">Investigation Platform</p>

                <div className="login-divider" />

                <h2>Welcome back</h2>
                <p className="login-description">
                    Sign in to access your investigation workspace.
                </p>

                <form onSubmit={handleSubmit}>
                    <label>Email address</label>
                    <div className="login-input">
                        <Mail size={18} />
                        <input
                            type="email"
                            placeholder="Enter your email"
                            value={email}
                            onChange={(e) => setEmail(e.target.value)}
                            required
                        />
                    </div>

                    <label>Password</label>
                    <div className="login-input">
                        <Lock size={18} />
                        <input
                            type="password"
                            placeholder="Enter your password"
                            value={password}
                            onChange={(e) => setPassword(e.target.value)}
                            required
                        />
                    </div>

                    {error && <div className="login-error">{error}</div>}

                    <button className="login-button" disabled={loading}>
                        {loading ? "Signing in..." : "Sign in"}
                        {!loading && <ArrowRight size={18} />}
                    </button>
                </form>

                <div className="login-security">
                    <Lock size={14} />
                    Secure authentication · JWT protected access
                </div>
            </div>
        </div>
    );
}

export default Login;
