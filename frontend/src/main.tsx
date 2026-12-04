import React from "react";
import ReactDOM from "react-dom/client";
import { App } from "./app/App";
import { SessionProvider } from "./app/session";
import "./styles/tokens.css";
import "./styles/base.css";

ReactDOM.createRoot(document.getElementById("root")!).render(
  <React.StrictMode>
    <SessionProvider>
      <App />
    </SessionProvider>
  </React.StrictMode>,
);

import "./styles/results.css";
