import type { FormEvent } from "react";
import { useEffect, useState } from "react";

import hulatLogo from "./assets/logo-hulat.png";
import uc3mLogo from "./assets/logo-uc3m.png";
import { ImportPanel } from "./components/ImportPanel";
import { AwardsPage } from "./pages/AwardsPage";
import { AuthorsPage } from "./pages/AuthorsPage";
import { EngagementPage } from "./pages/EngagementPage";
import { ProjectsPage } from "./pages/ProjectsPage";
import { PropertyPage } from "./pages/PropertyPage";
import { PublicationsPage } from "./pages/PublicationsPage";
import { ReportsPage } from "./pages/ReportsPage";
import { ThesesPage } from "./pages/ThesesPage";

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

type AppView = "login" | "dashboard";

function getCurrentView(): AppView {
  if (typeof window === "undefined") {
    return "login";
  }

  return window.location.hash === "#dashboard" ? "dashboard" : "login";
}

function redirectToDashboard() {
  const dashboardUrl = new URL("index.html#dashboard", window.location.href);
  window.location.assign(dashboardUrl.toString());
}

function LoginScreen() {
  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    redirectToDashboard();
  }

  return (
    <main className="login-shell">
      <section className="login-panel" aria-label="Acceso a la plataforma">
        <div className="login-brand-panel">
          <div className="login-brand-top">
            <img
              src={hulatLogo}
              alt="Logo de Human Language and Accessibility Technologies Group"
              className="login-brand-logo login-brand-logo-hulat"
            />
          </div>

          <div className="login-brand-copy">
            <p className="login-brand-kicker">Universidad Carlos III de Madrid</p>
            <h1>Plataforma de Visualización de Datos HULAT</h1>
          </div>

          <div className="login-brand-bottom">
            <img
              src={uc3mLogo}
              alt="Logo de la Universidad Carlos III de Madrid"
              className="login-brand-logo login-brand-logo-uc3m"
            />
          </div>
        </div>

        <div className="login-form-panel">
          <div className="login-form-card">
            <div className="login-form-heading">
              <p className="eyebrow login-eyebrow">Acceso</p>
              <h2>Acceso Personal de Investigación</h2>
            </div>

            <form className="login-form" onSubmit={handleSubmit}>
              <label className="login-field">
                <span>Usuario</span>
                <input
                  className="login-input"
                  type="text"
                  name="username"
                  autoComplete="off"
                  placeholder="Introduce tu usuario"
                />
              </label>

              <label className="login-field">
                <span>{"Contrase\u00f1a"}</span>
                <input
                  className="login-input"
                  type="password"
                  name="password"
                  autoComplete="off"
                  placeholder={"Introduce tu contrase\u00f1a"}
                />
              </label>

              <div className="login-actions">
                <button className="login-submit" type="submit">
                  Acceder
                </button>
              </div>
            </form>
          </div>
        </div>
      </section>
    </main>
  );
}

function DashboardScreen() {
  const [activeTab, setActiveTab] = useState<(typeof TABS)[number]>("Publicaciones");
  const [showImportPanel, setShowImportPanel] = useState(false);
  const [dashboardRefreshToken, setDashboardRefreshToken] = useState(0);

  return (
    <div className="app-shell">
      <header className="hero">
        <div className="hero-logo-panel">
          <img src={hulatLogo} alt="Logo de Human Language and Accessibility Technologies Group" className="hero-logo-image" />
        </div>

        <div className="hero-copy">
          <p className="eyebrow">Human Language and Accessibility Technologies Group</p>
          <h1>Plataforma de Visualización de Datos HULAT</h1>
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
            <ImportPanel onUploadComplete={() => setDashboardRefreshToken((current) => current + 1)} />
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
        {activeTab === "Autores" ? <AuthorsPage key={`authors-${dashboardRefreshToken}`} refreshToken={dashboardRefreshToken} /> : null}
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

export function App() {
  const [view, setView] = useState<AppView>(getCurrentView);

  useEffect(() => {
    function syncView() {
      setView(getCurrentView());
    }

    window.addEventListener("hashchange", syncView);
    syncView();

    return () => {
      window.removeEventListener("hashchange", syncView);
    };
  }, []);

  return view === "dashboard" ? <DashboardScreen /> : <LoginScreen />;
}
