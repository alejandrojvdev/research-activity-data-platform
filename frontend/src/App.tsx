import type { FormEvent } from "react";
import { useEffect, useState } from "react";

import hulatLogo from "./assets/logo-hulat.png";
import uc3mLogo from "./assets/logo-uc3m.png";
import { AssistantChat } from "./components/AssistantChat";
import { ImportPanel } from "./components/ImportPanel";
import { AwardsPage } from "./pages/AwardsPage";
import { AuthorsPage } from "./pages/AuthorsPage";
import { EngagementPage } from "./pages/EngagementPage";
import { ProjectsPage } from "./pages/ProjectsPage";
import { PropertyPage } from "./pages/PropertyPage";
import { PublicationsPage } from "./pages/PublicationsPage";
import { ReportsPage } from "./pages/ReportsPage";
import { ThesesPage } from "./pages/ThesesPage";

// Las pestanas son el mapa principal de dominios del dashboard.
const TABS = [
  "Publicaciones",
  "Autores",
  "Proyectos",
  "Patentes y marcas",
  "Informes",
  "Divulgacion y formacion",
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
  // La app usa el hash como navegacion ligera en lugar de un router completo.
  const dashboardUrl = new URL("index.html#dashboard", window.location.href);
  window.location.assign(dashboardUrl.toString());
}

function redirectToLogin() {
  const loginUrl = new URL("index.html", window.location.href);
  loginUrl.hash = "";
  window.location.assign(loginUrl.toString());
}

function LoginScreen() {
  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    // La pantalla de login actual es visual; no hay autenticacion real.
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
            <h1>Plataforma de Visualizacion de Datos HULAT</h1>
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
              <h2>Acceso Personal de Investigacion</h2>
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
                <span>Contrasena</span>
                <input
                  className="login-input"
                  type="password"
                  name="password"
                  autoComplete="off"
                  placeholder="Introduce tu contrasena"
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

  useEffect(() => {
    if (!showImportPanel) {
      return;
    }

    function handleKeyDown(event: KeyboardEvent) {
      if (event.key === "Escape") {
        setShowImportPanel(false);
      }
    }

    window.addEventListener("keydown", handleKeyDown);
    return () => {
      window.removeEventListener("keydown", handleKeyDown);
    };
  }, [showImportPanel]);

  return (
    <div className="app-shell dashboard-shell">
      <header className="topbar">
        <div className="topbar-brand">
          <img src={hulatLogo} alt="Logo de Human Language and Accessibility Technologies Group" className="topbar-logo" />
          <div className="topbar-brand-copy">
            <strong>HULAT</strong>
            <span>Plataforma de visualizacion de datos</span>
          </div>
        </div>

        <nav className="topbar-nav" aria-label="Secciones de datos">
          {TABS.map((tab) => (
            <button
              key={tab}
              className={tab === activeTab ? "topbar-link active" : "topbar-link"}
              type="button"
              onClick={() => setActiveTab(tab)}
            >
              {tab}
            </button>
          ))}
        </nav>

        <div className="topbar-actions">
          <button className="topbar-logout-button" type="button" onClick={redirectToLogin}>
            Cerrar sesion
          </button>

          <button
            className={showImportPanel ? "topbar-import-button active" : "topbar-import-button"}
            type="button"
            onClick={() => setShowImportPanel(true)}
          >
            Importar datos
          </button>
        </div>
      </header>

      <main className="dashboard-content">
        <div className="dashboard-surface">
          {/* Cada pagina consume su propio endpoint summary y se vuelve a montar
              cuando refreshToken cambia tras una importacion. */}
          {activeTab === "Publicaciones" ? (
            <PublicationsPage key={`publications-${dashboardRefreshToken}`} refreshToken={dashboardRefreshToken} />
          ) : null}
          {activeTab === "Autores" ? (
            <AuthorsPage key={`authors-${dashboardRefreshToken}`} refreshToken={dashboardRefreshToken} />
          ) : null}
          {activeTab === "Proyectos" ? <ProjectsPage key={`projects-${dashboardRefreshToken}`} /> : null}
          {activeTab === "Patentes y marcas" ? <PropertyPage key={`property-${dashboardRefreshToken}`} /> : null}
          {activeTab === "Informes" ? <ReportsPage key={`reports-${dashboardRefreshToken}`} /> : null}
          {activeTab === "Divulgacion y formacion" ? <EngagementPage key={`engagement-${dashboardRefreshToken}`} /> : null}
          {activeTab === "Premios" ? <AwardsPage key={`awards-${dashboardRefreshToken}`} /> : null}
          {activeTab === "TFEs" ? <ThesesPage key={`theses-${dashboardRefreshToken}`} /> : null}
        </div>
      </main>

      {showImportPanel ? (
        <div className="dashboard-modal-backdrop" role="presentation" onClick={() => setShowImportPanel(false)}>
          <section
            className="dashboard-modal"
            role="dialog"
            aria-modal="true"
            aria-labelledby="dashboard-import-title"
            onClick={(event) => event.stopPropagation()}
          >
            <div className="dashboard-modal-header">
              <div>
                <p className="eyebrow">Importacion</p>
                <h2 id="dashboard-import-title">Importar datos a la plataforma</h2>
              </div>

              <button className="dialog-close" type="button" onClick={() => setShowImportPanel(false)}>
                Cerrar
              </button>
            </div>

            <ImportPanel onUploadComplete={() => setDashboardRefreshToken((current) => current + 1)} />
          </section>
        </div>
      ) : null}

      <AssistantChat activeTab={activeTab} />
    </div>
  );
}

export function App() {
  const [view, setView] = useState<AppView>(getCurrentView);

  useEffect(() => {
    function syncView() {
      // Mantiene React sincronizado con cambios manuales del hash en la URL.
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
