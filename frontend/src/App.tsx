import { useState } from "react";

import { AwardsPage } from "./pages/AwardsPage";
import { AuthorsPage } from "./pages/AuthorsPage";
import { EngagementPage } from "./pages/EngagementPage";
import { ProjectsPage } from "./pages/ProjectsPage";
import { PropertyPage } from "./pages/PropertyPage";
import { PublicationsPage } from "./pages/PublicationsPage";
import { ReportsPage } from "./pages/ReportsPage";
import { ThesesPage } from "./pages/ThesesPage";
import { UploadDropzone } from "./components/UploadDropzone";

const TABS = [
  "Publicaciones",
  "Autores",
  "Proyectos",
  "Patentes y marcas",
  "Informes",
  "Divulgación y formación",
  "Premios",
  "TFEs",
] as const;

export function App() {
  const [activeTab, setActiveTab] = useState<(typeof TABS)[number]>("Publicaciones");
  const [showImportPanel, setShowImportPanel] = useState(false);
  const [dashboardRefreshToken, setDashboardRefreshToken] = useState(0);

  return (
    <div className="app-shell">
      <header className="hero">
        <div className="hero-copy">
          <p className="eyebrow">Universidad Carlos III de Madrid</p>
          <h1>Plataforma de Visualización de Datos CESyA</h1>
          <p className="hero-summary">
            El diseño de pestañas nace del dato real: producción científica, autoría transversal, cartera de proyectos,
            activos registrados, informes, divulgación, premios y tesis.
          </p>
        </div>
        <div className="hero-actions">
          <button
            className={showImportPanel ? "import-toggle active" : "import-toggle"}
            type="button"
            onClick={() => setShowImportPanel((value) => !value)}
          >
            Importar datos
          </button>
          {showImportPanel ? (
            <UploadDropzone onUploadComplete={() => setDashboardRefreshToken((current) => current + 1)} />
          ) : null}
        </div>
      </header>

      <nav className="tabs-nav" aria-label="Secciones de datos">
        {TABS.map((tab) => (
          <button
            key={tab}
            className={tab === activeTab ? "tab-link active" : "tab-link"}
            type="button"
            onClick={() => setActiveTab(tab)}
          >
            {tab}
          </button>
        ))}
      </nav>

      <main className="content-panel">
        {activeTab === "Publicaciones" ? <PublicationsPage key={`publications-${dashboardRefreshToken}`} refreshToken={dashboardRefreshToken} /> : null}
        {activeTab === "Autores" ? <AuthorsPage key={`authors-${dashboardRefreshToken}`} /> : null}
        {activeTab === "Proyectos" ? <ProjectsPage key={`projects-${dashboardRefreshToken}`} /> : null}
        {activeTab === "Patentes y marcas" ? <PropertyPage key={`property-${dashboardRefreshToken}`} /> : null}
        {activeTab === "Informes" ? <ReportsPage key={`reports-${dashboardRefreshToken}`} /> : null}
        {activeTab === "Divulgación y formación" ? <EngagementPage key={`engagement-${dashboardRefreshToken}`} /> : null}
        {activeTab === "Premios" ? <AwardsPage key={`awards-${dashboardRefreshToken}`} /> : null}
        {activeTab === "TFEs" ? <ThesesPage key={`theses-${dashboardRefreshToken}`} /> : null}
      </main>
    </div>
  );
}
