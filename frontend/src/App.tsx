import { BrowserRouter, Link, Route, Routes } from "react-router-dom";

import { IntakePage } from "./pages/IntakePage";
import { WorkspacePage } from "./pages/WorkspacePage";

export default function App() {
  return (
    <BrowserRouter>
      <div className="shell">
        <header className="topbar">
          <Link to="/" className="brand">
            JD Assistant
          </Link>
        </header>
        <main>
          <Routes>
            <Route path="/" element={<IntakePage />} />
            <Route path="/drafts/:draftId" element={<WorkspacePage />} />
          </Routes>
        </main>
      </div>
    </BrowserRouter>
  );
}