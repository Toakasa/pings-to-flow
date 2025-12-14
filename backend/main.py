import os
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from loader_gcs import load_all_city_data
from flow_bundles import (
    bundle_goal1_edges_sequence,
    bundle_goal2_od_pair,
    bundle_goal3_od_pair_through_edges,
    bundle_goal4_from_origin,
    bundle_goal5_to_destination,
    bundle_goal6_from_origin_through_edges,
    bundle_goal7_through_edges_to_destination,
)
from models import BundleRequest, BundleResponse, PathItem
from utils import normalize_bundle_keys

app = FastAPI(title="Pings-to-Flow Backend")

# Open CORS for MVP
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ------------------------------------------------------------
# LAZY GLOBAL DATA
# ------------------------------------------------------------
DATA = None


def ensure_data_loaded():
    """Load data at FIRST request, NOT during Cloud Run startup."""
    global DATA
    if DATA is None:
        print("⏳ Loading city data from GCS (lazy)...")
        DATA = load_all_city_data()
        print("✅ City data loaded.")


@app.get("/status")
def status():
    ensure_data_loaded()
    return {
        "edges": len(DATA["edges_gdf"]),
        "trips": len(DATA["trips_df"]),
        "nodes": len(DATA["nodes_gdf"]),
        "city": os.getenv("CITY", "LA"),
        "bucket": os.getenv("GCS_BUCKET"),
        "project": os.getenv("GCS_PROJECT_ID"),
    }


@app.post("/bundle", response_model=BundleResponse)
def compute_bundle(req: BundleRequest):
    ensure_data_loaded()   # ← NOW SAFE

    trips_df = DATA["trips_df"]

    if req.goal == 1:
        bundle, subset = bundle_goal1_edges_sequence(trips_df, req.selected_edges)
    elif req.goal == 2:
        if not (req.origin_id and req.dest_id):
            raise HTTPException(400, "origin_id and dest_id required for goal 2")
        bundle, subset = bundle_goal2_od_pair(trips_df, req.origin_id, req.dest_id)
    elif req.goal == 3:
        if not (req.origin_id and req.dest_id):
            raise HTTPException(400, "origin_id and dest_id required for goal 3")
        bundle, subset = bundle_goal3_od_pair_through_edges(
            trips_df, req.origin_id, req.dest_id, req.selected_edges
        )
    elif req.goal == 4:
        if not req.origin_id:
            raise HTTPException(400, "origin_id required for goal 4")
        bundle, subset = bundle_goal4_from_origin(trips_df, req.origin_id)
    elif req.goal == 5:
        if not req.dest_id:
            raise HTTPException(400, "dest_id required for goal 5")
        bundle, subset = bundle_goal5_to_destination(trips_df, req.dest_id)
    elif req.goal == 6:
        if not req.origin_id:
            raise HTTPException(400, "origin_id required for goal 6")
        bundle, subset = bundle_goal6_from_origin_through_edges(
            trips_df, req.origin_id, req.selected_edges
        )
    elif req.goal == 7:
        if not req.dest_id:
            raise HTTPException(400, "dest_id required for goal 7")
        bundle, subset = bundle_goal7_through_edges_to_destination(
            trips_df, req.selected_edges, req.dest_id
        )
    else:
        raise HTTPException(400, "Invalid goal. Must be 1..7")

    bundle = normalize_bundle_keys(bundle)

    # Optional path return
    paths_out = None
    if req.include_paths:
        sub = subset.head(req.max_paths)
        paths_out = [
            PathItem(
                origin_id=str(r["origin_id"]),
                dest_id=str(r["dest_id"]),
                edge_seq=list(r["edge_seq"]),
                flow=float(r["flow"]),
            )
            for _, r in sub.iterrows()
        ]

    return BundleResponse(
        bundle=bundle,
        num_paths=len(subset),
        paths=paths_out,
    )

