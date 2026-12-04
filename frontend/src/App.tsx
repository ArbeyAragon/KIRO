import { lazy, Suspense } from "react";
import { BrowserRouter, Route, Routes } from "react-router-dom";

import { Layout } from "./components/Layout";
import { PlaceholderPage } from "./pages/PlaceholderPage";
import { SeniorHome } from "./pages/SeniorHome";
import "./styles/tokens.css";

const ScamShield = lazy(() =>
  import("./pages/ScamShield").then((module) => ({ default: module.ScamShield })),
);
const SafeHomeScan = lazy(() =>
  import("./pages/SafeHomeScan").then((module) => ({ default: module.SafeHomeScan })),
);

export function AppRoutes() {
  return (
    <Suspense fallback={<p role="status">Loading Guardian Circle…</p>}>
      <Routes>
        <Route element={<Layout />}>
          <Route index element={<SeniorHome />} />
          <Route path="scam" element={<ScamShield />} />
          <Route path="scan" element={<SafeHomeScan />} />
          <Route
            path="dashboard"
            element={
              <PlaceholderPage titleKey="nav.dashboard" bodyKey="placeholder.dashboard" />
            }
          />
        </Route>
      </Routes>
    </Suspense>
  );
}

export default function App() {
  return (
    <BrowserRouter>
      <AppRoutes />
    </BrowserRouter>
  );
}
