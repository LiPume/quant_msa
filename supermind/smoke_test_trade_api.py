"""Run INSIDE the SuperMind research environment, not on a normal local Python env.

Purpose: verify that the free simulation account is logged in and TradeAPI can be reached.
Do not put your account id into Git.
"""
from tick_trade_api.api import TradeAPI

ACCOUNT_ID = "PUT_YOUR_SIM_ACCOUNT_ID_HERE"

trade_api = TradeAPI(account_id=ACCOUNT_ID)
print("portfolio:", trade_api.portfolio)
print("positions:", trade_api.positions)
print("orders:", trade_api.get_orders())
print("tradelogs:", trade_api.get_tradelogs())
