"""Run INSIDE SuperMind research environment.

Upload targets/latest_targets.csv first. This script only PREVIEWS targets and account state.
It intentionally does not send orders. Codex should implement a simulation executor only after
unit tests and explicit user approval.
"""
import pandas as pd
from tick_trade_api.api import TradeAPI

ACCOUNT_ID = "PUT_YOUR_SIM_ACCOUNT_ID_HERE"
TARGET_FILE = "latest_targets.csv"

trade_api = TradeAPI(account_id=ACCOUNT_ID)
targets = pd.read_csv(TARGET_FILE)

required = {"symbol", "target_weight"}
missing = required - set(targets.columns)
if missing:
    raise ValueError("missing columns: %s" % sorted(missing))

print("=== TARGETS ===")
print(targets)
print("=== ACCOUNT ===")
print(trade_api.portfolio)
print("=== CURRENT POSITIONS ===")
print(trade_api.positions)
print("\nDRY RUN ONLY: no order submitted.")
