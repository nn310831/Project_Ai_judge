import React from "react";
import ReactDOM from "react-dom/client";
import { DesktopGate, desktopMode } from "./app/Desktop";
import { App } from "./app/App";
import { SessionProvider } from "./app/session";
import "./styles/tokens.css";
import "./styles/base.css";

ReactDOM.createRoot(document.getElementById("root")!).render(
  <React.StrictMode>
    {desktopMode ? (
      <DesktopGate>
        <SessionProvider desktop>
          <App />
        </SessionProvider>
      </DesktopGate>
    ) : (
      <SessionProvider>
        <App />
      </SessionProvider>
    )}
  </React.StrictMode>,
);

import "./styles/results.css";

import "./styles/desktop.css";
