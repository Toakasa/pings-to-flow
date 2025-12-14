"""
Load trips, edges, nodes directly from GCS into memory.

Uses temporary files for GPKG to avoid Fiona+BytesIO issues.
"""

import os
import tempfile
from io import BytesIO

import pandas as pd
import geopandas as gpd
from google.cloud import storage

from config import settings

PROJECT_ID = settings.GCS_PROJECT_ID
BUCKET_NAME = settings.GCS_BUCKET
CITY = settings.CITY


TRIPS_BLOB = f"{CITY}/trips.parquet"
EDGES_BLOB = f"{CITY}/edges.gpkg"
NODES_BLOB = f"{CITY}/nodes.gpkg"

_client = None
_bucket = None


def _get_bucket():
    """Get or create the global GCS bucket client."""
    global _client, _bucket
    if _bucket is None:
        _client = storage.Client(project=PROJECT_ID)
        _bucket = _client.bucket(BUCKET_NAME)
    return _bucket


def _download_blob_to_temp(blob_name: str, suffix: str):
    """
    Download a GCS blob to a temporary file and return the local path.
    """
    bucket = _get_bucket()
    blob = bucket.blob(blob_name)
    if not blob.exists():
        raise FileNotFoundError(f"GCS file not found: gs://{BUCKET_NAME}/{blob_name}")

    fd, tmp_path = tempfile.mkstemp(suffix=suffix)
    os.close(fd)
    blob.download_to_filename(tmp_path)
    return tmp_path


def load_trips_from_gcs() -> pd.DataFrame:
    print(f"📥 Loading trips from GCS: gs://{BUCKET_NAME}/{TRIPS_BLOB}")
    bucket = _get_bucket()
    blob = bucket.blob(TRIPS_BLOB)
    if not blob.exists():
        raise FileNotFoundError(f"Trips file not found in GCS: gs://{BUCKET_NAME}/{TRIPS_BLOB}")

    data = blob.download_as_bytes()
    df = pd.read_parquet(BytesIO(data))
    print(f"   → Loaded {len(df)} trips")
    return df


def load_edges_from_gcs() -> gpd.GeoDataFrame:
    print(f"📥 Loading edges from GCS: gs://{BUCKET_NAME}/{EDGES_BLOB}")
    tmp_path = _download_blob_to_temp(EDGES_BLOB, suffix=".gpkg")
    gdf = gpd.read_file(tmp_path)
    print(f"   → Loaded {len(gdf)} edges")
    return gdf


def load_nodes_from_gcs() -> gpd.GeoDataFrame:
    print(f"📥 Loading nodes from GCS: gs://{BUCKET_NAME}/{NODES_BLOB}")
    tmp_path = _download_blob_to_temp(NODES_BLOB, suffix=".gpkg")
    gdf = gpd.read_file(tmp_path)
    print(f"   → Loaded {len(gdf)} nodes")
    return gdf


def load_all_city_data():
    """
    Main entry: load trips, edges, nodes into memory.

    Returns:
        dict with:
          - trips_df   : pandas.DataFrame
          - edges_gdf  : GeoDataFrame
          - nodes_gdf  : GeoDataFrame
          - edges_geom : dict edge_id -> geometry
    """
    trips_df = load_trips_from_gcs()
    edges_gdf = load_edges_from_gcs()
    nodes_gdf = load_nodes_from_gcs()

    # Optional geometry lookup dict for edge_id → geometry
    if "edge_id" not in edges_gdf.columns:
        raise KeyError("edges.gpkg must have an 'edge_id' column")

    edges_geom = edges_gdf.set_index("edge_id")["geometry"].to_dict()

    return {
        "trips_df": trips_df,
        "edges_gdf": edges_gdf,
        "nodes_gdf": nodes_gdf,
        "edges_geom": edges_geom,
    }
