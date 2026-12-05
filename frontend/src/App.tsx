import React, { Suspense, lazy } from "react";
import { BrowserRouter, Routes, Route, Navigate } from "react-router-dom";
import { MotionConfig } from "framer-motion";
import { ThemeProvider } from "./context/ThemeContext";
import { AuthProvider } from "./context/AuthContext";
import { ProtectedRoute } from "./components/layout/ProtectedRoute";
import { AppShell } from "./components/layout/AppShell";
import { LandingPage } from "./pages/LandingPage";
import { LoginPage } from "./pages/LoginPage";
import { SignupPage } from "./pages/SignupPage";

const DashboardPage = lazy(() => import("./pages/DashboardPage").then((module) => ({ default: module.DashboardPage })));
const ModelsPage = lazy(() => import("./pages/ModelsPage").then((module) => ({ default: module.ModelsPage })));
const MonitoringPage = lazy(() => import("./pages/MonitoringPage").then((module) => ({ default: module.MonitoringPage })));
const LedgerPage = lazy(() => import("./pages/LedgerPage").then((module) => ({ default: module.LedgerPage })));
const SettingsPage = lazy(() => import("./pages/SettingsPage").then((module) => ({ default: module.SettingsPage })));
const UploadAnalyzePage = lazy(() => import("./pages/UploadAnalyzePage").then((module) => ({ default: module.UploadAnalyzePage })));
const CasesPage = lazy(() => import("./pages/CasesPage").then((module) => ({ default: module.CasesPage })));
const AuditPage = lazy(() => import("./pages/AuditPage").then((module) => ({ default: module.AuditPage })));

const ProtectedShell: React.FC<{ children: React.ReactNode }> = ({ children }) => (
  <ProtectedRoute>
    <AppShell>{children}</AppShell>
  </ProtectedRoute>
);

export const App: React.FC = () => {
  if (import.meta.env.MODE === "portfolio") {
    return (
      <MotionConfig reducedMotion="user">
        <ThemeProvider><BrowserRouter><LandingPage /></BrowserRouter></ThemeProvider>
      </MotionConfig>
    );
  }
  return (
    <MotionConfig reducedMotion="user">
      <ThemeProvider>
        <AuthProvider>
          <BrowserRouter>
            <Suspense fallback={<p role="status" className="p-6">Loading workspace…</p>}>
            <Routes>
              <Route path="/" element={<LandingPage />} />
              <Route path="/login" element={<LoginPage />} />
              <Route path="/signup" element={<SignupPage />} />
              <Route
                path="/dashboard"
                element={
                  <ProtectedShell>
                    <DashboardPage />
                  </ProtectedShell>
                }
              />
              <Route
                path="/upload"
                element={
                  <ProtectedShell>
                    <UploadAnalyzePage />
                  </ProtectedShell>
                }
              />
              <Route
                path="/models"
                element={
                  <ProtectedShell>
                    <ModelsPage />
                  </ProtectedShell>
                }
              />
              <Route
                path="/monitoring"
                element={
                  <ProtectedShell>
                    <MonitoringPage />
                  </ProtectedShell>
                }
              />
              <Route
                path="/ledger"
                element={
                  <ProtectedShell>
                    <LedgerPage />
                  </ProtectedShell>
                }
              />
              <Route
                path="/settings"
                element={
                  <ProtectedShell>
                    <SettingsPage />
                  </ProtectedShell>
                }
              />
              <Route path="/investigations" element={<ProtectedShell><CasesPage /></ProtectedShell>} />
              <Route path="/audit" element={<ProtectedShell><AuditPage /></ProtectedShell>} />
              <Route path="*" element={<Navigate to="/" replace />} />
            </Routes>
            </Suspense>
          </BrowserRouter>
        </AuthProvider>
      </ThemeProvider>
    </MotionConfig>
  );
};

export default App;
