import { makeAutoObservable, runInAction } from "mobx";
import { api, STAGES, type Application, type Funnel, type NewApplication, type Stage } from "../api";

export class BoardStore {
  applications: Application[] = [];
  funnel: Funnel | null = null;
  upcoming: Application[] = [];
  search = "";
  selectedId: number | null = null;
  error: string | null = null;

  constructor() {
    makeAutoObservable(this);
  }

  get filtered() {
    const q = this.search.trim().toLowerCase();
    return q
      ? this.applications.filter((a) => `${a.company} ${a.position} ${a.notes}`.toLowerCase().includes(q))
      : this.applications;
  }

  get columns(): Record<Stage, Application[]> {
    const columns = Object.fromEntries(STAGES.map((s) => [s, [] as Application[]])) as Record<Stage, Application[]>;
    for (const app of this.filtered) columns[app.stage].push(app);
    for (const s of STAGES) columns[s].sort((a, b) => a.position_in_stage - b.position_in_stage);
    return columns;
  }

  get selected() {
    return this.applications.find((a) => a.id === this.selectedId) ?? null;
  }

  get staleCount() {
    return this.applications.filter((a) => a.stale).length;
  }

  setSearch(value: string) {
    this.search = value;
  }

  select(id: number | null) {
    this.selectedId = id;
  }

  clearError() {
    this.error = null;
  }

  async load() {
    try {
      const [apps, funnel, upcoming] = await Promise.all([api.list(), api.stats(), api.upcoming()]);
      runInAction(() => {
        this.applications = apps;
        this.funnel = funnel;
        this.upcoming = upcoming;
      });
    } catch (e) {
      this.fail(e);
    }
  }

  async add(data: NewApplication) {
    await this.attempt(() => api.create(data));
  }

  async save(id: number, data: Partial<Application>) {
    await this.attempt(() => api.update(id, data));
  }

  async remove(id: number) {
    this.selectedId = null;
    await this.attempt(() => api.remove(id));
  }

  /** Optimistic: the card jumps immediately, the server's numbering replaces ours after reload. */
  async move(id: number, stage: Stage, index: number) {
    const app = this.applications.find((a) => a.id === id);
    if (!app) return;
    const column = this.columns[stage].filter((a) => a.id !== id);
    column.splice(index, 0, app);
    app.stage = stage;
    column.forEach((a, i) => (a.position_in_stage = i + 1));
    await this.attempt(() => api.move(id, stage, index));
  }

  private async attempt(action: () => Promise<unknown>) {
    try {
      await action();
      runInAction(() => (this.error = null));
    } catch (e) {
      this.fail(e);
    }
    await this.load();
  }

  private fail(e: unknown) {
    runInAction(() => (this.error = e instanceof Error ? e.message : "Something went wrong."));
  }
}

export const board = new BoardStore();
