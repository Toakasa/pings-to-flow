from typing import List, Optional, Dict
from pydantic import BaseModel


class BundleRequest(BaseModel):
    goal: int  # 1..7
    selected_edges: List[int] = []
    origin_id: Optional[str] = None
    dest_id: Optional[str] = None
    include_paths: bool = False       # whether to return full contributing paths
    max_paths: int = 100              # limit to avoid huge responses


class PathItem(BaseModel):
    origin_id: str
    dest_id: str
    edge_seq: List[int]
    flow: float


class BundleResponse(BaseModel):
    bundle: Dict[int, float]                 # edge_id -> total_flow
    num_paths: int                           # number of contributing paths
    paths: Optional[List[PathItem]] = None   # returned if include_paths=True
