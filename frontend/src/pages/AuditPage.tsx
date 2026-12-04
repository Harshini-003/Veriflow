import { useEffect, useState } from "react";
import { Navigate } from "react-router-dom";
import { useAuth } from "../context/AuthContext";
import { apiClient } from "../services/api";

interface AuditEvent {
  id: number;
  actor_id: number | null;
  action: string;
  resource: string;
  resource_id: string;
  created_at: string;
}

export function AuditPage() {
  const { user } = useAuth();
  const [events, setEvents] = useState<AuditEvent[] | null>(null);
  const [action, setAction] = useState("");
  const [error, setError] = useState(false);
  const [offset, setOffset] = useState(0);
  const isAdmin = user?.role === "Admin";
  const pageSize = 25;

  useEffect(() => {
    if (!isAdmin) return;
    const controller = new AbortController();
    setEvents(null);
    setError(false);
    apiClient.get<AuditEvent[]>("/api/audit", {
      params: { action: action || undefined, offset, limit: pageSize },
      signal: controller.signal,
    }).then(({ data }) => setEvents(data)).catch(() => {
      if (!controller.signal.aborted) setError(true);
    });
    return () => controller.abort();
  }, [isAdmin, offset, action]);

  if (!isAdmin) return <Navigate to="/ledger" replace />;

  return (
    <section className="vf-card p-5">
      <h1 className="font-display text-2xl font-bold">Governance events</h1>
      <label className="mt-3 block text-sm">
        Event type
        <select className="vf-input mt-1 max-w-xs" value={action}
          onChange={(event) => { setAction(event.target.value); setOffset(0); }}>
          <option value="">All event types</option>
          <option value="prediction.recorded">Prediction recorded</option>
          <option value="dataset.analyzed">Dataset analyzed</option>
          <option value="dataset.deleted">Dataset deleted</option>
          <option value="case.created">Case created</option>
          <option value="case.updated">Case updated</option>
          <option value="user.created">User created</option>
          <option value="model.promoted">Model promoted</option>
          <option value="model.rolled_back">Model rolled back</option>
          <option value="policy.updated">Risk policy updated</option>
        </select>
      </label>
      {error && <p role="alert">Governance events could not be loaded.</p>}
      {!error && events === null && <p role="status">Loading events…</p>}
      {events?.length === 0 && <p>No matching events.</p>}
      {events && events.length > 0 && (
        <div className="overflow-x-auto">
          <table className="mt-4 w-full text-left text-sm">
            <thead><tr><th>Time</th><th>Action</th><th>Resource</th><th>Actor ID</th></tr></thead>
            <tbody>{events.map((event) => (
              <tr className="border-t border-[var(--vf-border)]" key={event.id}>
                <td className="py-2">{new Date(event.created_at + "Z").toLocaleString()}</td>
                <td>{event.action}</td><td>{event.resource} #{event.resource_id}</td>
                <td>{event.actor_id ?? "System"}</td>
              </tr>
            ))}</tbody>
          </table>
        </div>
      )}
      <div className="mt-4 flex gap-2">
        <button className="vf-secondary" type="button" disabled={!offset}
          onClick={() => setOffset((value) => Math.max(0, value - pageSize))}>Previous</button>
        <button className="vf-secondary" type="button" disabled={events?.length !== pageSize}
          onClick={() => setOffset((value) => value + pageSize)}>Next</button>
      </div>
    </section>
  );
}
