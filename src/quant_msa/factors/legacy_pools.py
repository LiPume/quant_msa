"""Load the exact frozen style rankings from the preserved final strategy source."""

from __future__ import annotations

import ast
from pathlib import Path

LEGACY_NAMES = {
    "zhiliang": "quality",
    "dongliang": "momentum",
    "hongli": "dividend",
    "jiazhi": "value",
    "dibodong": "low_volatility",
}


def load_legacy_style_pools(source_path: Path | str | None = None) -> dict[str, list[str]]:
    """Parse rankings without importing/executing broker-platform legacy code."""
    if source_path is None:
        source_path = (
            Path(__file__).resolve().parents[3]
            / "references"
            / "legacy"
            / "legacy_final_strategy.py"
        )
    tree = ast.parse(Path(source_path).read_text(encoding="utf-8"))
    pools: dict[str, list[str]] = {}
    for node in tree.body:
        if not isinstance(node, ast.Assign) or len(node.targets) != 1:
            continue
        target = node.targets[0]
        if isinstance(target, ast.Name) and target.id in LEGACY_NAMES:
            pools[LEGACY_NAMES[target.id]] = list(ast.literal_eval(node.value))
    missing = set(LEGACY_NAMES.values()) - set(pools)
    if missing:
        raise ValueError(f"legacy strategy is missing style pools: {sorted(missing)}")
    return pools
