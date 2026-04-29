from pathlib import Path

from dealwatcher.config import load_deals


def test_load_default_deals():
    deals = load_deals(Path("deals.yaml"))
    ids = [d.id for d in deals]
    # Must contain all six target deals from the spec.
    assert set(ids) >= {"apollo", "qxo_phase2", "mubadala", "core_specialty", "purehealth", "humain"}


def test_per_deal_overrides_apply():
    deals = {d.id: d for d in load_deals(Path("deals.yaml"))}
    # Apollo overrides outbound to 5d
    assert deals["apollo"].stall_days.outbound == 5
    # Mubadala has the slowest outbound in the spec
    assert deals["mubadala"].stall_days.outbound == 14
    # Defaults still apply where not overridden
    assert deals["qxo_phase2"].stall_days.outbound == 7
