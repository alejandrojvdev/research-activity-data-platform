import type { FormEvent } from "react";
import { useEffect, useState } from "react";

import hulatLogo from "./assets/logo-hulat.png";
import uc3mLogo from "./assets/logo-uc3m.png";
import { useAuth } from "./auth/AuthContext";
import { AssistantChat } from "./components/AssistantChat";
import { ImportPanel } from "./components/ImportPanel";
import type { AuthUser } from "./api/client";
import { AwardsPage } from "./pages/AwardsPage";
import { AuthorsPage } from "./pages/AuthorsPage";
import { EngagementPage } from "./pages/EngagementPage";
import { ProjectsPage } from "./pages/ProjectsPage";
import { PropertyPage } from "./pages/PropertyPage";
import { PublicationsPage } from "./pages/PublicationsPage";
import { ReportsPage } from "./pages/ReportsPage";
import { ThesesPage } from "./pages/ThesesPage";

// Las pestañas son el mapa principal de dominios del dashboard.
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
type ThemeMode = "light" | "dark";

function SunIcon() {
  return (
    <svg className="theme-switch-icon theme-switch-icon-sun" viewBox="0 0 24 24" aria-hidden="true" focusable="false">
      <circle cx="12" cy="12" r="4" />
      <path d="M12 2.5v2.2" />
      <path d="M12 19.3v2.2" />
      <path d="m4.6 4.6 1.6 1.6" />
      <path d="m17.8 17.8 1.6 1.6" />
      <path d="M2.5 12h2.2" />
      <path d="M19.3 12h2.2" />
      <path d="m4.6 19.4 1.6-1.6" />
      <path d="m17.8 6.2 1.6-1.6" />
    </svg>
  );
}

function MoonIcon() {
  return (
    <svg className="theme-switch-icon theme-switch-icon-moon" viewBox="0 0 24 24" aria-hidden="true" focusable="false">
      <path d="M20.4 14.1A7.8 7.8 0 0 1 9.9 3.6a8.6 8.6 0 1 0 10.5 10.5Z" />
    </svg>
  );
}

function MenuIcon({ open }: { open: boolean }) {
  return (
    <svg className="topbar-menu-icon" viewBox="0 0 24 24" aria-hidden="true" focusable="false">
      {open ? (
        <>
          <path d="M6 6 18 18" />
          <path d="M18 6 6 18" />
        </>
      ) : (
        <>
          <path d="M4 7h16" />
          <path d="M4 12h16" />
          <path d="M4 17h16" />
        </>
      )}
    </svg>
  );
}

function getCurrentView(): AppView {
  if (typeof window === "undefined") {
    return "login";
  }

  return window.location.hash === "#dashboard" ? "dashboard" : "login";
}

function redirectToDashboard() {
  // La app usa el hash como navegación ligera en lugar de un router completo.
  const dashboardUrl = new URL("index.html#dashboard", window.location.href);
  window.location.assign(dashboardUrl.toString());
}

function redirectToLogin() {
  const loginUrl = new URL("index.html", window.location.href);
  loginUrl.hash = "";
  window.location.assign(loginUrl.toString());
}

function getInitialThemeMode(): ThemeMode {
  if (typeof window === "undefined") {
    return "light";
  }
  const stored = window.localStorage.getItem("hulat-dashboard-theme");
  if (stored === "light" || stored === "dark") {
    return stored;
  }
  return window.matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light";
}

function LoginScreen() {
  const { login, register, isLoading } = useAuth();
  const [mode, setMode] = useState<"login" | "register">("login");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [fullName, setFullName] = useState("");
  const [errorMessage, setErrorMessage] = useState<string | null>(null);
  const [isSubmitting, setIsSubmitting] = useState(false);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setErrorMessage(null);
    setIsSubmitting(true);

    try {
      if (mode === "register") {
        await register({
          email,
          password,
          full_name: fullName.trim() || undefined,
        });
      } else {
        await login({ email, password });
      }
      redirectToDashboard();
    } catch (error) {
      setErrorMessage(error instanceof Error ? error.message : "No se pudo completar la autenticacion");
    } finally {
      setIsSubmitting(false);
    }
  }

  const isBusy = isSubmitting || isLoading;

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
              <h2>{mode === "login" ? "Acceso Personal de Investigacion" : "Registro de usuario"}</h2>
              <p>Usa una cuenta con dominio inf.uc3m.es si la restriccion de dominio esta activa.</p>
            </div>

            <form className="login-form" onSubmit={handleSubmit}>
              {mode === "register" ? (
                <label className="login-field">
                  <span>Nombre completo</span>
                  <input
                    className="login-input"
                    type="text"
                    name="full_name"
                    autoComplete="name"
                    placeholder="Nombre Apellido"
                    value={fullName}
                    onChange={(event) => setFullName(event.target.value)}
                  />
                </label>
              ) : null}

              <label className="login-field">
                <span>Email</span>
                <input
                  className="login-input"
                  type="email"
                  name="email"
                  autoComplete="email"
                  placeholder="usuario@inf.uc3m.es"
                  value={email}
                  onChange={(event) => setEmail(event.target.value)}
                  required
                />
              </label>

              <label className="login-field">
                <span>Contraseña</span>
                <input
                  className="login-input"
                  type="password"
                  name="password"
                  autoComplete={mode === "register" ? "new-password" : "current-password"}
                  placeholder="Introduce tu contrasena"
                  value={password}
                  onChange={(event) => setPassword(event.target.value)}
                  minLength={mode === "register" ? 8 : undefined}
                  required
                />
              </label>

              {errorMessage ? (
                <p className="login-error" role="alert">
                  {errorMessage}
                </p>
              ) : null}

              <div className="login-actions">
                <button className="login-submit" type="submit" disabled={isBusy}>
                  {isBusy ? "Procesando..." : mode === "login" ? "Acceder" : "Registrarse"}
                </button>
              </div>
            </form>

            <button
              className="login-secondary-action"
              type="button"
              onClick={() => {
                setMode((current) => (current === "login" ? "register" : "login"));
                setErrorMessage(null);
              }}
            >
              {mode === "login" ? "Crear una cuenta" : "Ya tengo cuenta"}
            </button>
          </div>
        </div>
      </section>
    </main>
  );
}

function DashboardScreen({
  themeMode,
  onThemeChange,
  user,
  onLogout,
}: {
  themeMode: ThemeMode;
  onThemeChange: (mode: ThemeMode) => void;
  user: AuthUser;
  onLogout: () => void;
}) {
  const [activeTab, setActiveTab] = useState<(typeof TABS)[number]>("Publicaciones");
  const [showImportPanel, setShowImportPanel] = useState(false);
  const [isTabMenuOpen, setIsTabMenuOpen] = useState(false);
  const [dashboardRefreshToken, setDashboardRefreshToken] = useState(0);

  useEffect(() => {
    if (!showImportPanel && !isTabMenuOpen) {
      return;
    }

    function handleKeyDown(event: KeyboardEvent) {
      if (event.key === "Escape") {
        setShowImportPanel(false);
        setIsTabMenuOpen(false);
      }
    }

    window.addEventListener("keydown", handleKeyDown);
    return () => {
      window.removeEventListener("keydown", handleKeyDown);
    };
  }, [showImportPanel, isTabMenuOpen]);

  function handleTabSelection(tab: (typeof TABS)[number]) {
    setActiveTab(tab);
    setIsTabMenuOpen(false);
  }

  return (
    <div className="app-shell dashboard-shell">
      <header className={isTabMenuOpen ? "topbar tab-menu-open" : "topbar"}>
        <div className="topbar-brand">
          <img src={hulatLogo} alt="Logo de Human Language and Accessibility Technologies Group" className="topbar-logo" />
          <div className="topbar-brand-copy">
            <strong>HULAT</strong>
            <span>Plataforma de visualización de datos</span>
          </div>
        </div>

        <button
          className="topbar-menu-button"
          type="button"
          aria-label={isTabMenuOpen ? "Cerrar menú de pestañas" : "Abrir menú de pestañas"}
          aria-expanded={isTabMenuOpen}
          aria-controls="dashboard-tab-menu"
          onClick={() => setIsTabMenuOpen((current) => !current)}
        >
          <MenuIcon open={isTabMenuOpen} />
          <span>Secciones</span>
        </button>

        <nav className="topbar-nav" aria-label="Secciones de datos">
          {TABS.map((tab) => (
            <button
              key={tab}
              className={tab === activeTab ? "topbar-link active" : "topbar-link"}
              type="button"
              onClick={() => handleTabSelection(tab)}
            >
              {tab}
            </button>
          ))}
        </nav>

        <div className="topbar-actions">
          <div className="theme-switch" role="group" aria-label="Modo de interfaz">
            <button
              className={themeMode === "light" ? "active" : ""}
              type="button"
              aria-label="Activar modo claro"
              aria-pressed={themeMode === "light"}
              title="Modo claro"
              onClick={() => onThemeChange("light")}
            >
              <SunIcon />
            </button>
            <button
              className={themeMode === "dark" ? "active" : ""}
              type="button"
              aria-label="Activar modo oscuro"
              aria-pressed={themeMode === "dark"}
              title="Modo oscuro"
              onClick={() => onThemeChange("dark")}
            >
              <MoonIcon />
            </button>
          </div>

          <div className="topbar-user" title={user.email}>
            <span>{user.full_name || user.email}</span>
            <small>{user.role}</small>
          </div>

          <button className="topbar-logout-button" type="button" onClick={onLogout}>
            Cerrar sesion
          </button>

          <button
            className={showImportPanel ? "topbar-import-button active" : "topbar-import-button"}
            type="button"
            onClick={() => {
              setIsTabMenuOpen(false);
              setShowImportPanel(true);
            }}
          >
            Importar datos
          </button>
        </div>

        <nav
          id="dashboard-tab-menu"
          className={isTabMenuOpen ? "topbar-menu-panel open" : "topbar-menu-panel"}
          aria-label="Seleccionar sección del dashboard"
        >
          <div className="topbar-menu-header">
            <div className="topbar-menu-brand">
              <img src={hulatLogo} alt="Logo de Human Language and Accessibility Technologies Group" />
              <div>
                <span>Visualización de datos grupo HULAT</span>
              </div>
            </div>

            <button
              className="topbar-menu-close"
              type="button"
              aria-label="Cerrar menú de secciones"
              onClick={() => setIsTabMenuOpen(false)}
            >
              <MenuIcon open={true} />
            </button>
          </div>

          <div className="topbar-menu-links">
            {TABS.map((tab) => (
              <button
                key={tab}
                className={tab === activeTab ? "topbar-menu-link active" : "topbar-menu-link"}
                type="button"
                onClick={() => handleTabSelection(tab)}
              >
                {tab}
              </button>
            ))}
          </div>
        </nav>
      </header>

      <main className="dashboard-content">
        <div className="dashboard-surface">
          {/* Cada página consume su propio endpoint summary y se vuelve a montar
              cuando refreshToken cambia tras una importación. */}
          {activeTab === "Publicaciones" ? (
            <PublicationsPage key={`publications-${dashboardRefreshToken}`} refreshToken={dashboardRefreshToken} />
          ) : null}
          {activeTab === "Autores" ? (
            <AuthorsPage key={`authors-${dashboardRefreshToken}`} refreshToken={dashboardRefreshToken} />
          ) : null}
          {activeTab === "Proyectos" ? <ProjectsPage key={`projects-${dashboardRefreshToken}`} /> : null}
          {activeTab === "Patentes y marcas" ? <PropertyPage key={`property-${dashboardRefreshToken}`} /> : null}
          {activeTab === "Informes" ? <ReportsPage key={`reports-${dashboardRefreshToken}`} /> : null}
          {activeTab === "Divulgación y formación" ? <EngagementPage key={`engagement-${dashboardRefreshToken}`} /> : null}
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
                <p className="eyebrow">Importación</p>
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
  const { user, isLoading, logout } = useAuth();
  const [view, setView] = useState<AppView>(getCurrentView);
  const [themeMode, setThemeMode] = useState<ThemeMode>(getInitialThemeMode);

  useEffect(() => {
    document.documentElement.dataset.theme = themeMode;
    window.localStorage.setItem("hulat-dashboard-theme", themeMode);
  }, [themeMode]);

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

  useEffect(() => {
    if (isLoading) {
      return;
    }
    if (view === "dashboard" && !user) {
      redirectToLogin();
    }
    if (view === "login" && user) {
      redirectToDashboard();
    }
  }, [isLoading, user, view]);

  function handleLogout() {
    logout();
    redirectToLogin();
  }

  if (view === "dashboard" && isLoading) {
    return (
      <main className="login-shell">
        <section className="login-panel" aria-label="Comprobando sesion">
          <div className="login-form-panel">
            <div className="login-form-card">
              <div className="login-form-heading">
                <p className="eyebrow login-eyebrow">Acceso</p>
                <h2>Comprobando sesion</h2>
              </div>
            </div>
          </div>
        </section>
      </main>
    );
  }

  return view === "dashboard" ? (
    user ? (
      <DashboardScreen themeMode={themeMode} onThemeChange={setThemeMode} user={user} onLogout={handleLogout} />
    ) : (
      <LoginScreen />
    )
  ) : (
    <LoginScreen />
  );
}
