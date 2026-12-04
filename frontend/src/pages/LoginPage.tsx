import React, { useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { motion } from "framer-motion";
import { ShieldCheck, Sparkles, ArrowRight, ShieldAlert } from "lucide-react";
import { authApi } from "../services/api";
import { useAuth } from "../context/AuthContext";
import { ThemeToggle } from "../components/common/ThemeToggle";

export const LoginPage: React.FC = () => {
  const { login, demoLogin } = useAuth();
  const navigate = useNavigate();
  const [demoEnabled, setDemoEnabled] = useState(false);
  useEffect(() => {
    let active = true;
    authApi.capabilities().then(({ demo_enabled }) => { if (active) setDemoEnabled(demo_enabled); }).catch(() => {});
    return () => { active = false; };
  }, []);
  const [email, setEmail] = useState("");
  const [visible, setVisible] = useState(false);
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setBusy(true);
    try {
      await login(email, password);
      navigate("/dashboard");
    } catch (err: unknown) {
      const msg = (err as { response?: { data?: { detail?: string } } })?.response?.data?.detail;
      setError(msg || "Invalid email or password.");
    } finally {
      setBusy(false);
    }
  };

  const handleDemo = async () => {
    setError(null);
    setBusy(true);
    try {
      await demoLogin();
      navigate("/dashboard");
    } catch {
      setError("Unable to reach authentication service.");
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="relative min-h-screen flex flex-col justify-center items-center px-4 py-12 overflow-hidden">
      <div className="absolute top-5 right-6">
        <ThemeToggle />
      </div>

      <motion.div
        initial={{ opacity: 0, y: 14 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.32 }}
        className="w-full max-w-md vf-card p-8 space-y-6"
      >
        <div className="text-center space-y-2">
          <Link to="/" className="inline-flex items-center gap-2 text-cyan-600 dark:text-cyan-400 font-display font-bold text-lg">
            <ShieldCheck className="h-6 w-6" />
            VERIFLOW
          </Link>
          <h1 className="font-display text-2xl font-bold text-slate-900 dark:text-white">Welcome back</h1>
          <p className="text-xs text-slate-500 dark:text-slate-400">
            Sign in to access the Fraud Command Center & CSV Studio
          </p>
        </div>

        {error && (
          <div role="alert" className="rounded-xl bg-red-500/12 border border-red-500/40 px-4 py-3 text-xs text-red-700 dark:text-red-300 flex items-center gap-2">
            <ShieldAlert className="h-4 w-4 shrink-0" />
            {error}
          </div>
        )}

        {demoEnabled && <div className="space-y-2.5">
          <motion.button
            whileTap={{ scale: 0.98 }}
            type="button"
            disabled={busy}
            onClick={handleDemo}
            className="w-full flex items-center justify-center gap-2 px-4 py-2.5 rounded-xl bg-emerald-500/15 hover:bg-emerald-500/25 border border-emerald-500/40 text-emerald-700 dark:text-emerald-300 font-semibold text-sm transition"
          >
            <Sparkles className="h-4 w-4" />
            Try the analyst demo
          </motion.button>

        </div>}

        {demoEnabled && <div className="relative flex items-center py-1">
          <div className="flex-grow border-t border-slate-200 dark:border-slate-800" />
          <span className="px-3 text-[11px] uppercase tracking-wider text-slate-400">
            Or sign in with credentials
          </span>
          <div className="flex-grow border-t border-slate-200 dark:border-slate-800" />
        </div>}

        <form onSubmit={handleSubmit} className="space-y-4">
          <div>
            <label htmlFor="login-email" className="block text-xs font-semibold text-slate-700 dark:text-slate-300 mb-1.5">
              Work Email
            </label>
            <input
              id="login-email"
              autoComplete="username"
              type="email"
              required
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              placeholder="analyst@veriflow.ai"
              className="w-full vf-input"
            />
          </div>
          <div>
            <label htmlFor="login-password" className="block text-xs font-semibold text-slate-700 dark:text-slate-300 mb-1.5">
              Password
            </label>
            <input
              id="login-password"
              autoComplete="current-password"
              type={visible ? "text" : "password"}
              required
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder="••••••••••••"
              className="w-full vf-input"
            />
          </div>
          <button type="button" onClick={() => setVisible(!visible)} aria-controls="login-password" className="text-sm font-semibold text-[var(--vf-accent)]">{visible ? "Hide password" : "Show password"}</button>
          <motion.button
            whileTap={{ scale: 0.98 }}
            type="submit"
            disabled={busy}
            className="w-full flex items-center justify-center gap-2 px-4 py-2.5 rounded-xl bg-gradient-to-r from-cyan-600 to-indigo-600 hover:from-cyan-500 hover:to-indigo-500 text-white font-semibold text-sm shadow-lg shadow-cyan-600/20 transition"
          >
            {busy ? "Signing In..." : "Sign In"}
            <ArrowRight className="h-4 w-4" />
          </motion.button>
        </form>

        <p className="text-center text-xs text-slate-500 dark:text-slate-400">
          Need an institutional account?{" "}
          <Link to="/signup" className="text-cyan-600 dark:text-cyan-400 hover:underline font-semibold">
            Create account
          </Link>
        </p>
      </motion.div>
    </div>
  );
};
