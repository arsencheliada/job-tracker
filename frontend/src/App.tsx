import { observer } from "mobx-react-lite";
import { useEffect } from "react";
import { api } from "./api";
import { Board } from "./components/Board";
import { DetailDrawer } from "./components/DetailDrawer";
import { AddForm, FunnelCard, Upcoming } from "./components/Sidebar";
import { board } from "./stores/BoardStore";

export const App = observer(() => {
  useEffect(() => {
    board.load();
  }, []);

  return (
    <div className="app">
      <header>
        <h1>Job Search Board</h1>
        <input placeholder="Search company, role, notes" value={board.search} onChange={(e) => board.setSearch(e.target.value)} />
        {board.staleCount > 0 && <span className="chip warn">{board.staleCount} waiting 2+ weeks</span>}
        <a className="button" href={api.exportUrl}>Export CSV</a>
      </header>
      {board.error && <p className="error" onClick={() => board.clearError()}>{board.error}</p>}
      <div className="layout">
        <div className="side">
          <AddForm />
          <Upcoming />
          <FunnelCard />
        </div>
        <Board />
      </div>
      <DetailDrawer />
    </div>
  );
});
