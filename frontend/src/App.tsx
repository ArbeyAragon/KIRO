import { BrowserRouter, Route, Routes } from "react-router-dom";

import { Layout } from "./components/Layout";
import { PlaceholderPage } from "./pages/PlaceholderPage";
import { ScamShield } from "./pages/ScamShield";
import { SeniorHome } from "./pages/SeniorHome";
import "./styles/tokens.css";

export function AppRoutes() {
  return (
    <Routes>
      <Route element={<Layout />}>
        <Route index element={<SeniorHome />} />
        <Route path="scam" element={<ScamShield />} />
        <Route
          path="scan"
          element={<PlaceholderPage titleKey="nav.scan" bodyKey="placeholder.scan" />}
        />
        <Route
          path="dashboard"
          element={
            <PlaceholderPage titleKey="nav.dashboard" bodyKey="placeholder.dashboard" />
          }
        />
      </Route>
    </Routes>
  );
}

export default function App() {
  return (
    <BrowserRouter>
      <AppRoutes />
    </BrowserRouter>
  );
}
