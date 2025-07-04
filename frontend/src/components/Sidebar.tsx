import { observer } from "mobx-react-lite";
import { useState } from "react";
import type { Stage } from "../api";
import { board } from "../stores/BoardStore";

export const AddForm = observer(() => {
  const [company, setCompany] = useState("");
  const [position, setPosition] = useState("");
  const [url, setUrl] = useState("");
  const [stage, setStage] = useState<Stage>("wishlist");

  return (
    <form
      className="card add"
      onSubmit={async (e) => {
        e.preventDefault();
        await board.add({ company, position, url, source: "", stage });
        setCompany(""); setPosition(""); setUrl("");
      }}
    >
      <h3>Add a job</h3>
      <input required placeholder="Company" value={company} onChange={(e) => setCompany(e.target.value)} />
      <input required placeholder="Position" value={position} onChange={(e) => setPosition(e.target.value)} />
      <input type="url" placeholder="Link to the vacancy" value={url} onChange={(e) => setUrl(e.target.value)} />
      <div className="row">
        <select value={stage} onChange={(e) => setStage(e.target.value as Stage)}>
          <option value="wishlist">Want to apply</option>
          <option value="applied">Already applied</option>
        </select>
        <button className="primary">Add</button>
      </div>
    </form>
  );
});

export const FunnelCard = observer(() => {
  const f = board.funnel;
  if (!f) return null;
  const max = Math.max(1, ...f.steps.map((s) => s.count));
  return (
    <section className="card">
      <h3>Funnel</h3>
      {f.steps.map((s) => (
        <div key={s.stage} className="funnel-row">
          <span className="name">{s.stage}</span>
          <span className="bar"><i style={{ width: `${(s.count / max) * 100}%` }} /></span>
          <span className="num">{s.count}</span>
          <span className="muted conv">{s.conversion !== null ? `${s.conversion}%` : ""}</span>
        </div>
      ))}
      <p className="muted">
        {f.active} in progress · {f.rejected} rejected
        {f.avg_days_to_first_reply !== null && ` · first reply in ${f.avg_days_to_first_reply} days on average`}
      </p>
    </section>
  );
});

export const Upcoming = observer(() => (
  <section className="card">
    <h3>Next steps</h3>
    {board.upcoming.length === 0 && <p className="muted">Nothing planned for the next 3 days.</p>}
    <ul className="upcoming">
      {board.upcoming.map((a) => (
        <li key={a.id} onClick={() => board.select(a.id)}>
          <span className="date">{a.next_action_on}</span>
          <span>{a.next_action} <span className="muted">· {a.company}</span></span>
        </li>
      ))}
    </ul>
  </section>
));
