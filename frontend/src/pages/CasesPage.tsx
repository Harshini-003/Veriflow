import { useEffect, useState } from "react";
import { apiClient } from "../services/api";
import { useAuth } from "../context/AuthContext";

type Status = "OPEN" | "IN_REVIEW" | "RESOLVED";
type Priority = "NORMAL" | "HIGH" | "URGENT";
type Outcome = "CONFIRMED_FRAUD" | "LEGITIMATE";
type QueueRow = { transaction_row_id: number; transaction_id: string; risk_score: number };
type CaseRow = QueueRow & { id: number; status: Status; priority: Priority; outcome: Outcome | null; assignee_id: number; updated_at: string };
type CaseEvent = { id: number; action: string; actor_id: number; created_at: string; details: { note?: string; status?: string; outcome?: string } };
const label = (value: string) => value.toLowerCase().replace(/_/g, " ");

export function CasesPage() {
  const { user } = useAuth();
  const [queue, setQueue] = useState<QueueRow[]>([]);
  const [cases, setCases] = useState<CaseRow[]>([]);
  const [selected, setSelected] = useState<CaseRow | null>(null);
  const [history, setHistory] = useState<CaseEvent[]>([]);
  const [historyError, setHistoryError] = useState(false);
  const [status, setStatus] = useState<Status>("OPEN");
  const [outcome, setOutcome] = useState<Outcome | "">("");
  const [priority, setPriority] = useState<Priority>("NORMAL");
  const [assignee, setAssignee] = useState("");
  const [note, setNote] = useState("");
  const [busy, setBusy] = useState(false);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const refresh = async () => {
    const [queueResponse, casesResponse] = await Promise.all([
      apiClient.get<QueueRow[]>("/api/cases/queue"),
      apiClient.get<CaseRow[]>("/api/cases"),
    ]);
    setQueue(queueResponse.data);
    setCases(casesResponse.data);
  };

  useEffect(() => {
    refresh().catch(() => setError("The investigation workspace could not be loaded."))
      .finally(() => setLoading(false));
  }, []);

  const selectedId = selected?.id;
  const selectedUpdated = selected?.updated_at;
  useEffect(() => {
    if (!selectedId) return;
    const controller = new AbortController();
    setHistoryError(false);
    apiClient.get<CaseEvent[]>(`/api/cases/${selectedId}/history`, { signal: controller.signal })
      .then(({ data }) => setHistory(data)).catch(() => {
        if (!controller.signal.aborted) setHistoryError(true);
      });
    return () => controller.abort();
  }, [selectedId, selectedUpdated]);

  const selectCase = (row: CaseRow) => {
    setHistory([]);
    setSelected(row);
    setStatus(row.status);
    setOutcome(row.outcome ?? "");
    setPriority(row.priority);
    setAssignee(String(row.assignee_id));
    setNote("");
  };

  const createCase = async (row: QueueRow) => {
    setBusy(true);
    setError("");
    try {
      const { data } = await apiClient.post<CaseRow>("/api/cases", { transaction_row_id: row.transaction_row_id });
      selectCase(data);
      await refresh();
    } catch {
      setError("The case could not be created. Refresh the queue before retrying.");
    } finally {
      setBusy(false);
    }
  };

  const saveCase = async (event: React.FormEvent) => {
    event.preventDefault();
    if (!selected || (status === "RESOLVED" && !outcome)) return;
    setBusy(true);
    setError("");
    try {
      const { data } = await apiClient.patch<CaseRow>(`/api/cases/${selected.id}`, {
        status, priority, outcome: status === "RESOLVED" ? outcome : null, note,
        assignee_id: user?.role === "Admin" && assignee && Number(assignee) !== selected.assignee_id
          ? Number(assignee) : undefined,
      });
      selectCase(data);
      await refresh();
    } catch {
      setError("The case could not be updated. Check the fields and try again.");
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="space-y-6">
      <header className="vf-card p-6">
        <h1 className="font-display text-2xl font-bold">Fraud investigations</h1>
        <p className="mt-1 text-sm text-[var(--vf-text-muted)]">Review flagged transactions and record human-confirmed outcomes.</p>
      </header>
      {error && <p role="alert" className="vf-card p-4 text-sm text-red-700">{error}</p>}
      {loading ? <p role="status">Loading investigations…</p> : (
        <div className="grid gap-6 lg:grid-cols-2">
          <section className="vf-card p-5">
            <h2 className="mb-4 text-lg font-bold">Flagged queue</h2>
            {queue.length === 0 && <p className="text-sm text-[var(--vf-text-muted)]">No flagged transactions are waiting for review.</p>}
            <ul className="divide-y divide-[var(--vf-border)]">
              {queue.map((row) => <li key={row.transaction_row_id} className="flex flex-wrap items-center justify-between gap-2 py-3">
                <div className="min-w-0 break-words text-sm"><strong>{row.transaction_id}</strong><p>Risk score {row.risk_score.toFixed(1)}</p></div>
                <button type="button" className="vf-primary text-sm" disabled={busy} onClick={() => createCase(row)}>Open case</button>
              </li>)}
            </ul>
          </section>
          <section className="vf-card p-5">
            <h2 className="mb-4 text-lg font-bold">Cases</h2>
            {cases.length === 0 && <p className="text-sm text-[var(--vf-text-muted)]">No cases to display.</p>}
            <ul className="divide-y divide-[var(--vf-border)]">
              {cases.map((row) => <li key={row.id} className="py-2">
                <button type="button" aria-pressed={selectedId === row.id} disabled={busy} className="flex w-full flex-wrap justify-between gap-2 rounded-md px-2 py-2 text-left text-sm hover:bg-[var(--vf-surface-muted)]" onClick={() => selectCase(row)}>
                  <strong>{row.transaction_id}</strong><span className="capitalize">{label(row.status)} · {label(row.priority)}</span>
                </button>
              </li>)}
            </ul>
          </section>
        </div>
      )}
      {selected && <section className="vf-card space-y-5 p-5">
        <h2 className="text-lg font-bold">Case {selected.id} · {selected.transaction_id}</h2>
        <form className="space-y-4" onSubmit={saveCase}>
          <div className="grid gap-4 sm:grid-cols-3">
            <label className="grid gap-1 text-sm">Status<select className="vf-input" value={status} onChange={(event) => setStatus(event.target.value as Status)}>
              <option value="OPEN">Open</option><option value="IN_REVIEW">In review</option><option value="RESOLVED">Resolved</option>
            </select></label>
            <label className="grid gap-1 text-sm">Priority<select className="vf-input" value={priority} onChange={(event) => setPriority(event.target.value as Priority)}>
              <option value="NORMAL">Normal</option><option value="HIGH">High</option><option value="URGENT">Urgent</option>
            </select></label>
            {status === "RESOLVED" && <label className="grid gap-1 text-sm">Confirmed outcome<select className="vf-input" required value={outcome} onChange={(event) => setOutcome(event.target.value as Outcome | "")}>
              <option value="">Choose an outcome</option><option value="CONFIRMED_FRAUD">Confirmed fraud</option><option value="LEGITIMATE">Legitimate</option>
            </select></label>}
            {user?.role === "Admin" && <label className="grid gap-1 text-sm">Assignee user ID<input type="number" min={1} className="vf-input" value={assignee} onChange={(event) => setAssignee(event.target.value)} /></label>}
          </div>
          <label className="grid gap-1 text-sm">Review note<textarea className="vf-input" maxLength={2000} value={note} onChange={(event) => setNote(event.target.value)} /></label>
          <button className="vf-primary text-sm" disabled={busy} type="submit">Save case</button>
        </form>
        <div className="border-t border-[var(--vf-border)] pt-4">
          <h3 className="text-sm font-bold">Review history</h3>
          {historyError && <p role="alert" className="mt-2 text-sm text-red-700">History is unavailable.</p>}
          <ul className="mt-2 space-y-2 text-sm">
            {history.map((event) => <li key={event.id}>
              <time dateTime={event.created_at}>{new Date(event.created_at).toLocaleString()}</time> · {event.details.status ? label(event.details.status) : event.action}
              {event.details.outcome && ` · ${label(event.details.outcome)}`}
              {event.details.note && <p className="whitespace-pre-wrap break-words">{event.details.note}</p>}
            </li>)}
          </ul>
        </div>
      </section>}
    </div>
  );
}
