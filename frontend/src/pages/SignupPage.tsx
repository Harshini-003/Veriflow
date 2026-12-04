import React, { useMemo, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { motion } from "framer-motion";
import { ShieldCheck, ArrowRight, ShieldAlert } from "lucide-react";
import { useAuth } from "../context/AuthContext";
import { ThemeToggle } from "../components/common/ThemeToggle";

function getPasswordStrength(pw: string): { label: string; score: number; color: string } {
  let score = 0;
  if (pw.length >= 12) score += 1;
  if (/[A-Z]/.test(pw) && /[a-z]/.test(pw)) score += 1;
  if (/[0-9]/.test(pw)) score += 1;
  if (/[^A-Za-z0-9]/.test(pw)) score += 1;

  if (score <= 1) return { label: "Weak", score: 25, color: "bg-red-500" };
  if (score === 2) return { label: "Fair", score: 50, color: "bg-amber-500" };
  if (score === 3) return { label: "Good", score: 75, color: "bg-cyan-500" };
  return { label: "Strong", score: 100, color: "bg-emerald-500" };
}

export const SignupPage: React.FC = () => {
  const { signup } = useAuth();
  const navigate = useNavigate();
  const [fullName, setFullName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [visible, setVisible] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const strength = useMemo(() => getPasswordStrength(password), [password]);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setBusy(true);
    try {
      await signup(fullName, email, password);
      navigate("/dashboard");
    } catch (err: unknown) {
      const msg = (err as { response?: { data?: { detail?: string } } })?.response?.data?.detail;
      setError(msg || "Sign up failed. Check your details.");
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
          <h1 className="font-display text-2xl font-bold text-slate-900 dark:text-white">Create your account</h1>
          <p className="text-xs text-slate-500 dark:text-slate-400">
            Create a Risk Analyst account for fraud review and model insights.
          </p>
        </div>

        {error && (
          <div className="rounded-xl bg-red-500/12 border border-red-500/40 px-4 py-3 text-xs text-red-700 dark:text-red-300 flex items-center gap-2">
            <ShieldAlert className="h-4 w-4 shrink-0" />
            {error}
          </div>
        )}

        <form onSubmit={handleSubmit} className="space-y-4">
          <div>
            <label className="block text-xs font-semibold text-slate-700 dark:text-slate-300 mb-1.5">
              Full Name
            </label>
            <input
              type="text"
              required
              minLength={2}
              value={fullName}
              onChange={(e) => setFullName(e.target.value)}
              placeholder="Maya Lin"
              className="w-full vf-input"
            />
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-700 dark:text-slate-300 mb-1.5">
              Work Email
            </label>
            <input
              type="email"
              required
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              placeholder="maya.lin@fintech.com"
              className="w-full vf-input"
            />
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-700 dark:text-slate-300 mb-1.5">
              Password
            </label>
            <input
              id="signup-password"
              autoComplete="new-password"
              type={visible ? "text" : "password"}
              required
              minLength={12}
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder="Minimum 12 characters"
              className="w-full vf-input"
            />
            <button type="button" onClick={() => setVisible(!visible)} aria-controls="signup-password" className="mt-2 text-sm font-semibold text-[var(--vf-accent)]">{visible ? "Hide password" : "Show password"}</button>
            {password && (
              <div className="mt-2 space-y-1">
                <div className="h-1.5 w-full rounded-full bg-slate-200 dark:bg-white/10 overflow-hidden">
                  <div
                    className={`h-full transition-all duration-300 ${strength.color}`}
                    style={{ width: `${strength.score}%` }}
                  />
                </div>
                <div className="text-[11px] text-slate-500 dark:text-slate-400">
                  Password strength:{" "}
                  <span className="text-slate-800 dark:text-slate-200 font-semibold">{strength.label}</span>
                </div>
              </div>
            )}
          </div>

          <motion.button
            whileTap={{ scale: 0.98 }}
            type="submit"
            disabled={busy}
            className="w-full flex items-center justify-center gap-2 px-4 py-2.5 rounded-xl bg-gradient-to-r from-cyan-600 to-indigo-600 hover:from-cyan-500 hover:to-indigo-500 text-white font-semibold text-sm shadow-lg shadow-cyan-600/20 transition"
          >
            {busy ? "Provisioning Account..." : "Create Account"}
            <ArrowRight className="h-4 w-4" />
          </motion.button>
        </form>

        <p className="text-center text-xs text-slate-500 dark:text-slate-400">
          Already provisioned?{" "}
          <Link to="/login" className="text-cyan-600 dark:text-cyan-400 hover:underline font-semibold">
            Sign in
          </Link>
        </p>
      </motion.div>
    </div>
  );
};
