import axios from "axios";

// Backend URL:
// 1) In dev: set VITE_BACKEND_URL in .env.local
// 2) Fallback to your Cloud Run URL
export const BACKEND_URL =
  import.meta.env.VITE_BACKEND_URL ||
  "https://pings-backend-948933951870.us-central1.run.app";

// GET /status
export async function fetchStatus() {
  const res = await axios.get(`${BACKEND_URL}/status`);
  return res.data; // { edges, trips, nodes, city, bucket, project }
}

// POST /bundle
// body must match BundleRequest from backend:
// { goal, selected_edges, origin_id?, dest_id?, include_paths?, max_paths? }
export async function fetchBundle(body) {
  const res = await axios.post(`${BACKEND_URL}/bundle`, body);
  return res.data; // BundleResponse
}

