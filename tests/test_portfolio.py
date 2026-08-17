from quant_msa.portfolio.routing import route_candidates


def test_route_deduplicates_and_preserves_order():
    pools = {
        "quality": ["A", "B", "C", "D"],
        "momentum": ["A", "E", "F", "G"],
        "dividend": ["D", "H", "I", "J"],
        "value": ["A", "I", "K", "L"],
        "low_volatility": ["H", "A", "M", "N"],
    }
    candidates, memberships, counts = route_candidates(pools, regime=-1, total=10)
    assert candidates == ["H", "A", "M", "D", "I", "J", "K"]
    assert len(candidates) == len(set(candidates))
    assert memberships["A"] == ["quality", "momentum", "value", "low_volatility"]
    assert sum(counts.values()) == 10
