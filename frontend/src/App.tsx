import { useState } from "react";

import { UploadDropzone } from "./components/UploadDropzone";
import { PublicationsPage } from "./pages/PublicationsPage";

const TABS = [
  "Publicaciones",
  "Autores",
  "Patentes y marcas",
  "Informes",
  "Divulgación y formación",
  "Premios",
  "TFEs",
];

export function App() {
  const [activeTab, setActiveTab] = useState("Publicaciones");
  const [showImportPanel, setShowImportPanel] = useState(false);
  const [dashboardRefreshToken, setDashboardRefreshToken] = useState(0);

  return (
    <div className="app-shell">
      <header className="hero">
        <div className="hero-copy">
          <p className="eyebrow">Universidad Carlos III de Madrid</p>
          <h1>Plataforma de Visualización de Datos CESyA</h1>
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
        {activeTab === "Publicaciones" ? (
          <PublicationsPage refreshToken={dashboardRefreshToken} />
        ) : (
          <section className="placeholder-card">
            <h2>{activeTab}</h2>
            <p>Sección reservada para la siguiente iteración del prototipo.</p>
          </section>
        )}
      </main>
    </div>
  );
}
