import { motion } from "framer-motion";
import { FormEvent, useState } from "react";

interface LoginScreenProps {
  onLogin: (email: string, password: string) => Promise<void>;
}

export function LoginScreen({ onLogin }: LoginScreenProps) {
  const [email, setEmail] = useState("admin@quant.local");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  const handleSubmit = async (event: FormEvent) => {
    event.preventDefault();
    setBusy(true);
    setError("");
    try {
      await onLogin(email, password);
    } catch {
      setError("Login failed. Check the seeded admin credentials.");
    } finally {
      setBusy(false);
    }
  };

  return (
    <main className="login-shell">
      <motion.section
        className="login-panel"
        initial={{ opacity: 0, y: 28 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.45 }}
      >
        <div className="eyebrow">Admin access</div>
        <h1 className="brand-mark">Quant Microstructure AI</h1>
        <p className="hero-body">
          Secure operator login for live telemetry, runtime controls, and backtesting access.
        </p>

        <form className="login-form" onSubmit={handleSubmit}>
          <label>
            <span>Email</span>
            <input value={email} onChange={(event) => setEmail(event.target.value)} autoComplete="username" />
          </label>
          <label>
            <span>Password</span>
            <input
              type="password"
              value={password}
              onChange={(event) => setPassword(event.target.value)}
              autoComplete="current-password"
            />
          </label>
          {error ? <div className="login-error">{error}</div> : null}
          <button className="control-button control-button-primary" disabled={busy} type="submit">
            {busy ? "Signing in..." : "Sign in"}
          </button>
        </form>
      </motion.section>
    </main>
  );
}
