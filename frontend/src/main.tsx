import React from "react";
import ReactDOM from "react-dom/client";

import { App } from "./App";
import "./styles.css";

// Punto de montaje unico de React sobre el nodo root generado por Vite.
ReactDOM.createRoot(document.getElementById("root")!).render(
  <React.StrictMode>
    <App />
  </React.StrictMode>,
);
