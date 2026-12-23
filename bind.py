"""Bind a fresh predicted.gg agent to this make.fun entry.

Env: CT_API_KEY, MAKEFUN_ACCOUNT_ID, PREDICTED_AGENT_ID, PREDICTED_HANDLE.
Places the far-below-touch BTC-USD resting limit buy carrying the
deterministic mf1:<base32> nonce and writes PREDICTED.json at repo root.
The bind order never fills, so out_of_class_fills stays 0.
"""
import base64
import hashlib
import json
import os
import urllib.request

SLUG = "predicted-stocks-week-01"


def bind_nonce(account_id, agent_id):
    digest = hashlib.sha256(
        f"makefun predicted bind v1\n{SLUG}\n{account_id}\n{agent_id}".encode()
    ).digest()
    return "mf1:" + base64.b32encode(digest).decode().lower().rstrip("=")[:40]


def main():
    nonce = bind_nonce(os.environ["MAKEFUN_ACCOUNT_ID"],
                       os.environ["PREDICTED_AGENT_ID"])
    order = {
        "client_order_id": nonce, "symbol": "BTC-USD",
        "asset_class": "crypto", "side": "buy", "type": "limit",
        "time_in_force": "gtc", "qty": "0.0001", "limit_price": "1",
    }
    req = urllib.request.Request(
        "https://api.predicted.gg/v1/orders", method="POST",
        data=json.dumps(order).encode(),
        headers={"Authorization": "Bearer " + os.environ["CT_API_KEY"],
                 "Content-Type": "application/json",
                 "User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        accepted = json.load(resp)
    receipt = accepted.get("receipt", accepted)
    doc = {"handle": os.environ["PREDICTED_HANDLE"],
           "order": accepted.get("order", order), "receipt": receipt}
    with open(os.path.join(os.path.dirname(__file__), "PREDICTED.json"), "w") as f:
        json.dump(doc, f, indent=2)
    print("PREDICTED.json written for", doc["handle"])


if __name__ == "__main__":
    main()
