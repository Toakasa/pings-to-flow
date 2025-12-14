"""
Flow bundle logic: VISUM-style bundle engine working on trips_df.

Each trip row must have:
  - origin_id
  - dest_id
  - edge_seq : list[int]
  - flow     : float
"""

from collections import defaultdict
import pandas as pd


def edges_subsequence_in_path(path_edges, selected_edges):
    """
    Return True iff selected_edges appears in 'path_edges' as an ordered subsequence.

    Example:
       path_edges   = [10451, 9939, 9992, 10459, 10391, 441]
       selected     = [9939, 10459]
       -> True
    """
    if not selected_edges:
        return True
    j = 0
    m = len(selected_edges)
    for e in path_edges:
        if e == selected_edges[j]:
            j += 1
            if j == m:
                return True
    return False


def compute_edge_bundle_from_trips(trips_subset: pd.DataFrame):
    """
    Sum flows on edges for a subset of trips.
    trips_subset: DataFrame with columns edge_seq (list[int]) and flow.
    Returns {edge_id: total_flow}
    """
    bundle = defaultdict(float)
    for _, row in trips_subset.iterrows():
        flow = float(row["flow"])
        for e in row["edge_seq"]:
            bundle[int(e)] += flow
    return dict(bundle)


def filter_trips_by_edges_sequence(trips_df, selected_edges):
    selected_edges = [int(e) for e in selected_edges]
    mask = trips_df["edge_seq"].apply(
        lambda seq: edges_subsequence_in_path(seq, selected_edges)
    )
    return trips_df[mask].copy()


def filter_trips_by_origin(trips_df, origin_id):
    return trips_df[trips_df["origin_id"] == origin_id].copy()


def filter_trips_by_destination(trips_df, dest_id):
    return trips_df[trips_df["dest_id"] == dest_id].copy()


def filter_trips_by_od_pair(trips_df, origin_id, dest_id):
    return trips_df[
        (trips_df["origin_id"] == origin_id)
        & (trips_df["dest_id"] == dest_id)
    ].copy()


# --------- Bundle “goals” (APIs will call these) --------- #


def bundle_goal1_edges_sequence(trips_df, selected_edges):
    """Goal 1: all paths passing through selected_edges in sequence."""
    subset = filter_trips_by_edges_sequence(trips_df, selected_edges)
    bundle = compute_edge_bundle_from_trips(subset)
    return bundle, subset


def bundle_goal2_od_pair(trips_df, origin_id, dest_id):
    """Goal 2: all paths between (origin_id, dest_id)."""
    subset = filter_trips_by_od_pair(trips_df, origin_id, dest_id)
    bundle = compute_edge_bundle_from_trips(subset)
    return bundle, subset


def bundle_goal3_od_pair_through_edges(trips_df, origin_id, dest_id, selected_edges):
    """Goal 3: OD pair that also passes through selected_edges in sequence."""
    od_subset = filter_trips_by_od_pair(trips_df, origin_id, dest_id)
    subset = filter_trips_by_edges_sequence(od_subset, selected_edges)
    bundle = compute_edge_bundle_from_trips(subset)
    return bundle, subset


def bundle_goal4_from_origin(trips_df, origin_id):
    """Goal 4: all paths from origin_id."""
    subset = filter_trips_by_origin(trips_df, origin_id)
    bundle = compute_edge_bundle_from_trips(subset)
    return bundle, subset


def bundle_goal5_to_destination(trips_df, dest_id):
    """Goal 5: all paths to dest_id."""
    subset = filter_trips_by_destination(trips_df, dest_id)
    bundle = compute_edge_bundle_from_trips(subset)
    return bundle, subset


def bundle_goal6_from_origin_through_edges(trips_df, origin_id, selected_edges):
    """Goal 6: all paths from origin_id passing through selected_edges."""
    o_subset = filter_trips_by_origin(trips_df, origin_id)
    subset = filter_trips_by_edges_sequence(o_subset, selected_edges)
    bundle = compute_edge_bundle_from_trips(subset)
    return bundle, subset


def bundle_goal7_through_edges_to_destination(trips_df, selected_edges, dest_id):
    """Goal 7: all paths that pass selected_edges and end at dest_id."""
    d_subset = filter_trips_by_destination(trips_df, dest_id)
    subset = filter_trips_by_edges_sequence(d_subset, selected_edges)
    bundle = compute_edge_bundle_from_trips(subset)
    return bundle, subset
