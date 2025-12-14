# (optional helper)
"""
Misc backend utilities. Currently small, but you can grow it.
"""


def normalize_bundle_keys(bundle: dict) -> dict:
    """
    Ensure JSON-serializable keys (convert edge_id ints to strings if needed).
    Frontend can treat them as strings or numbers.
    """
    out = {}
    for k, v in bundle.items():
        out[str(k)] = float(v)
    return out
