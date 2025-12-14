import React from "react";
import ReactDOM from "react-dom/client";
import App from "./App.jsx";
import "maplibre-gl/dist/maplibre-gl.css";
import "./styles.css"; // optional, see below
import "./index.css";
import maplibregl from "maplibre-gl";

maplibregl.workerUrl =
  import.meta.env.VITE_MAPLIBRE_WORKER_URL ||
  "maplibre-gl/dist/maplibre-gl.worker.js";
  
ReactDOM.createRoot(document.getElementById("root")).render(
  <React.StrictMode>
    <App />
  </React.StrictMode>
);
