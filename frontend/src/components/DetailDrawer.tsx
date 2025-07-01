import { observer } from "mobx-react-lite";
import { useEffect, useState } from "react";
import type { Application } from "../api";
import { board } from "../stores/BoardStore";

type Editable = Pick<Application, "location" | "remote" | "salary_min" | "salary_max" | "currency" | "source" | "next_action" | "next_action_on" | "notes" | "url">;

const pick = (a: Application): Editable => ({
  location: a.location, remote: a.remote, salary_min: a.salary_min, salary_max: a.salary_max, currency: a.currency,
  source: a.source, next_action: a.next_action, next_action_on: a.next_action_on, notes: a.notes, url: a.url,
});

export const DetailDrawer = observer(() => {
  const app = board.selected;
  const [form, setForm] = useState<Editable | null>(null);

  useEffect(() => {
    setForm(app ? pick(app) : null);
  }, [app?.id]); // eslint-disable-line react-hooks/exhaustive-deps

  if (!app || !form) return null;
  const set = <K extends keyof Editable>(key: K, value: Editable[K]) => setForm({ ...form, [key]: value });
  const num = (v: string) => (v ? Number(v) : null);

  return (
    <aside className="drawer">
      <button className="close" onClick={() => board.select(null)} aria-label="Close">×</button>
      <h2>{app.company}</h2>
      <p className="muted">{app.position} · {app.stage}{app.applied_on && ` · applied ${app.applied_on}`}</p>
      {app.url && <a href={app.url} target="_blank" rel="noreferrer">Open vacancy</a>}
      <form
        onSubmit={(e) => {
          e.preventDefault();
          board.save(app.id, { ...form, next_action_on: form.next_action_on || null });
        }}
      >
        <label>Next step <input value={form.next_action} onChange={(e) => set("next_action", e.target.value)} placeholder="e.g. Send test task" /></label>
        <label>When <input type="date" value={form.next_action_on ?? ""} onChange={(e) => set("next_action_on", e.target.value || null)} /></label>
        <div className="row">
          <label>Salary from <input type="number" min={0} value={form.salary_min ?? ""} onChange={(e) => set("salary_min", num(e.target.value))} /></label>
          <label>to <input type="number" min={0} value={form.salary_max ?? ""} onChange={(e) => set("salary_max", num(e.target.value))} /></label>
          <label>Currency <select value={form.currency} onChange={(e) => set("currency", e.target.value)}><option>USD</option><option>EUR</option><option>UAH</option></select></label>
        </div>
        <div className="row">
          <label>Location <input value={form.location} onChange={(e) => set("location", e.target.value)} /></label>
          <label className="inline"><input type="checkbox" checked={form.remote} onChange={(e) => set("remote", e.target.checked)} /> Remote</label>
        </div>
        <label>Source <input value={form.source} onChange={(e) => set("source", e.target.value)} placeholder="LinkedIn, Djinni, referral" /></label>
        <label>Notes <textarea rows={5} value={form.notes} onChange={(e) => set("notes", e.target.value)} /></label>
        <div className="row end">
          <button type="button" className="danger" onClick={() => board.remove(app.id)}>Delete</button>
          <button className="primary">Save</button>
        </div>
      </form>
    </aside>
  );
});
