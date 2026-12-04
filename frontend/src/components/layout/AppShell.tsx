import React, { useState } from "react";
import { NavLink, useLocation, useNavigate } from "react-router-dom";
import { motion } from "framer-motion";
import {
  LayoutDashboard,
  Trophy,
  Activity,
  ScrollText,
  Settings,
  LogOut,
  Menu,
  X,
  UserCheck,
  FileUp,
  ScanSearch,
} from "lucide-react";
import { useAuth } from "../../context/AuthContext";
import { Brand } from "../common/Brand";
import { ThemeToggle } from "../common/ThemeToggle";

const NAV_ITEMS = [
  { to: "/dashboard", label: "Command Center", icon: LayoutDashboard },
  { to: "/upload", label: "Upload & Analyze CSV", icon: FileUp },
  { to: "/models", label: "Model Arena", icon: Trophy },
  { to: "/monitoring", label: "Drift & MLOps", icon: Activity },
  { to: "/investigations", label: "Investigations", icon: ScanSearch },
  { to: "/ledger", label: "Transaction Ledger", icon: ScrollText },
  { to: "/settings", label: "System Settings", icon: Settings },
];

export const AppShell: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const navigation = user?.role === "Admin"
    ? [...NAV_ITEMS, { to: "/audit", label: "Governance events", icon: ScrollText }]
    : NAV_ITEMS;
  const location = useLocation();
  const [collapsed, setCollapsed] = useState(false);
  const [mobileOpen, setMobileOpen] = useState(false);

  const handleLogout = () => {
    logout();
    navigate("/login");
  };

  return (
    <div className="min-h-screen flex transition-colors duration-200">
      <a className="sr-only focus:not-sr-only focus:fixed focus:z-50 vf-primary" href="#main-content">Skip to content</a>
      {/* Desktop Sidebar */}
      <aside className={`hidden md:flex md:flex-col shrink-0 border-r border-[var(--vf-border)] bg-[var(--vf-sidebar)] backdrop-blur-xl transition-[width] ${collapsed ? "w-16" : "w-60"}`}>
        <div className="h-16 px-5 flex items-center gap-3 border-b border-slate-200 dark:border-slate-800/80">
          {collapsed ? null : <Brand />}
          <button type="button" onClick={() => setCollapsed(!collapsed)} aria-label={collapsed ? "Expand sidebar" : "Collapse sidebar"} className="ml-auto rounded-md p-1.5 text-slate-600 dark:text-slate-300">
            <Menu className="h-4 w-4" />
          </button>
        </div>

        <nav aria-label="Workspace" className="flex-1 px-3 py-5 space-y-1.5">
          {navigation.map(({ to, label, icon: Icon }) => {
            const active = location.pathname === to;
            return (
              <NavLink
                key={to}
                to={to}
                title={collapsed ? label : undefined}
                aria-label={collapsed ? label : undefined}
                className={`relative flex items-center gap-3 px-3.5 py-2.5 rounded-xl text-sm font-medium transition-colors ${
                  active
                    ? "text-cyan-700 dark:text-white"
                    : "text-slate-600 dark:text-slate-400 hover:text-slate-900 dark:hover:text-slate-100 hover:bg-slate-100/80 dark:hover:bg-white/5"
                }`}
              >
                {active && (
                  <motion.span
                    layoutId="vf-sidebar-pill"
                    transition={{ type: "spring", stiffness: 380, damping: 32 }}
                    className="absolute inset-0 rounded-xl bg-gradient-to-r from-cyan-500/15 to-indigo-500/15 border border-cyan-500/35"
                  />
                )}
                <Icon className={`relative z-10 h-4 w-4 ${active ? "text-cyan-600 dark:text-cyan-400" : ""}`} />
                <span className="relative z-10">{collapsed ? null : label}</span>
              </NavLink>
            );
          })}
        </nav>

        <div className="p-4 border-t border-slate-200 dark:border-slate-800/80 space-y-3">
          {user && !collapsed && (
            <div className="rounded-xl bg-slate-100/80 dark:bg-white/5 border border-slate-200 dark:border-white/10 p-3">
              <div className="flex items-center justify-between">
                <span className="text-xs font-semibold text-slate-900 dark:text-white truncate">
                  {user.full_name}
                </span>
                <UserCheck className="h-3.5 w-3.5 text-emerald-500 shrink-0" />
              </div>
              <div className="text-[11px] text-slate-500 dark:text-slate-400 truncate mt-0.5">
                {user.email}
              </div>
              <span
                className={`mt-2 inline-block px-2 py-0.5 rounded-md text-[10px] font-semibold uppercase tracking-wider border ${
                  user.role === "Admin"
                    ? "bg-indigo-500/15 text-indigo-700 dark:text-indigo-300 border-indigo-500/35"
                    : "bg-emerald-500/15 text-emerald-700 dark:text-emerald-300 border-emerald-500/35"
                }`}
              >
                {user.role}
              </span>
            </div>
          )}
          <motion.button
            whileTap={{ scale: 0.97 }}
            onClick={handleLogout}
            aria-label="Sign out"
            className="w-full flex items-center justify-center gap-2 px-3 py-2 rounded-xl text-xs font-semibold text-slate-700 dark:text-slate-300 hover:text-red-600 dark:hover:text-white bg-slate-100 dark:bg-white/5 hover:bg-red-500/10 border border-slate-200 dark:border-white/10 hover:border-red-500/35 transition"
          >
            <LogOut className="h-3.5 w-3.5" />
            {collapsed ? null : "Sign out"}
          </motion.button>
        </div>
      </aside>

      {/* Main Column */}
      <div className="flex-1 flex flex-col min-w-0">
        {/* Top Command Header */}
        <header className="sticky top-0 z-30 h-16 px-4 md:px-8 flex items-center justify-between border-b border-slate-200 dark:border-slate-800/80 bg-white/75 dark:bg-[#070B14]/75 backdrop-blur-xl">
          <div className="flex items-center gap-3">
            <button
              onClick={() => setMobileOpen(!mobileOpen)}
              aria-label="Workspace navigation"
              aria-expanded={mobileOpen}
              aria-controls="mobile-navigation"
              className="md:hidden p-2 rounded-lg text-slate-600 dark:text-slate-300 hover:bg-slate-100 dark:hover:bg-white/10"
            >
              {mobileOpen ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
            </button>
            <span className="text-sm font-semibold text-[var(--vf-text)]">Fraud Intelligence</span>
          </div>

          <div className="flex items-center gap-3">
            <ThemeToggle />
            {user && (
              <span className="hidden sm:inline-flex items-center px-2.5 py-1 rounded-lg bg-slate-100 dark:bg-white/5 border border-slate-200 dark:border-white/10 text-xs font-medium text-slate-700 dark:text-slate-300">
                {user.role}
              </span>
            )}
          </div>
        </header>

        {mobileOpen && (
          <nav id="mobile-navigation" aria-label="Workspace" className="md:hidden bg-white dark:bg-[#0D1320] border-b border-slate-200 dark:border-slate-800 px-4 py-3 space-y-1">
            {navigation.map(({ to, label, icon: Icon }) => (
              <NavLink
                key={to}
                to={to}
                onClick={() => setMobileOpen(false)}
                className={({ isActive }) =>
                  `flex items-center gap-3 px-3 py-2 rounded-lg text-sm font-medium ${
                    isActive
                      ? "bg-cyan-500/15 text-cyan-700 dark:text-cyan-300"
                      : "text-slate-700 dark:text-slate-300"
                  }`
                }
              >
                <Icon className="h-4 w-4" />
                {label}
              </NavLink>
            ))}
            <button
              onClick={handleLogout}
              className="w-full flex items-center gap-2 px-3 py-2 text-sm text-red-500 font-medium"
            >
              <LogOut className="h-4 w-4" />
              Sign Out
            </button>
          </nav>
        )}

        <main id="main-content" tabIndex={-1} className="flex-1 p-5 md:p-8 max-w-7xl w-full mx-auto">
          <motion.div
            key={location.pathname}
            initial={{ opacity: 0, y: 8 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.24 }}
          >
            {children}
          </motion.div>
        </main>
      </div>
    </div>
  );
};
