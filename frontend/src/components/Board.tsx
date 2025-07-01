import { observer } from "mobx-react-lite";
import { useState } from "react";
import { STAGES, type Application, type Stage } from "../api";
import { board } from "../stores/BoardStore";

const LABELS: Record<Stage, string> = {
  wishlist: "Wishlist", applied: "Applied", screening: "Screening", interview: "Interview",
  offer: "Offer", rejected: "Rejected", withdrawn: "Withdrawn",
};

const salary = (a: Application) => {
  if (!a.salary_min && !a.salary_max) return null;
  const fmt = (n: number | null) => (n ? `${Math.round(n / 100) / 10}k` : "?");
  return `${fmt(a.salary_min)}–${fmt(a.salary_max)} ${a.currency}`;
};

const Card = observer(({ app }: { app: Application }) => (
  <article
    className={`job-card ${app.stale ? "stale" : ""} ${board.selectedId === app.id ? "active" : ""}`}
    draggable
    data-card={app.id}
    onDragStart={(e) => e.dataTransfer.setData("text/plain", String(app.id))}
    onClick={() => board.select(app.id)}
  >
    <strong>{app.company}</strong>
    <span>{app.position}</span>
    <div className="card-meta">
      {app.remote && <span className="chip">remote</span>}
      {salary(app) && <span className="chip">{salary(app)}</span>}
      {app.stale && <span className="chip warn">follow up</span>}
    </div>
    {app.next_action && <div className="next">→ {app.next_action}{app.next_action_on && `, ${app.next_action_on}`}</div>}
  </article>
));

const Column = observer(({ stage }: { stage: Stage }) => {
  const [over, setOver] = useState(false);
  const cards = board.columns[stage];

  // Drop position = number of cards whose middle is above the cursor (ignoring the dragged card itself).
  const dropIndex = (e: React.DragEvent, draggedId: number) => {
    const others = [...e.currentTarget.querySelectorAll<HTMLElement>("[data-card]")].filter(
      (el) => Number(el.dataset.card) !== draggedId,
    );
    return others.filter((el) => el.getBoundingClientRect().top + el.offsetHeight / 2 < e.clientY).length;
  };

  return (
    <section
      className={`column ${stage} ${over ? "over" : ""}`}
      onDragOver={(e) => { e.preventDefault(); setOver(true); }}
      onDragLeave={() => setOver(false)}
      onDrop={(e) => {
        setOver(false);
        const id = Number(e.dataTransfer.getData("text/plain"));
        if (id) board.move(id, stage, dropIndex(e, id));
      }}
    >
      <h2>{LABELS[stage]} <span>{cards.length}</span></h2>
      {cards.map((app) => <Card key={app.id} app={app} />)}
    </section>
  );
});

export const Board = observer(() => (
  <div className="board">
    {STAGES.map((s) => <Column key={s} stage={s} />)}
  </div>
));
