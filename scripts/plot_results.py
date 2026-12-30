"""Trace the difference between a ticket join and actual receipts."""
from collections import Counter
from csv import DictReader
from decimal import Decimal
from pathlib import Path

import matplotlib as mpl
mpl.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import StrMethodFormatter

root = Path(__file__).resolve().parents[1]
with (root / "data/booking_flight.csv").open() as f:
    tickets = Counter(r["booking_id"] for r in DictReader(f))
with (root / "data/payment.csv").open() as f:
    payments = [(Decimal(r["amount_paid"]), tickets[r["booking_id"]])
                for r in DictReader(f) if r["payment_status"] == "Paid"]

joined = sum(amount * n for amount, n in payments)
assigned = sum(amount for amount, n in payments if n)
paid = sum(amount for amount, _ in payments)
changes = [joined, assigned - joined, paid - assigned, paid]
bottoms = [0, assigned, assigned, 0]
tops = [joined, joined, paid, paid]

fig, ax = plt.subplots(figsize=(8.8, 4.35), layout="constrained")
ax.set_title("Reconciling booking payments", loc="left", pad=18, fontsize=16)
colors = ["#506882", "#b44b34", "#24816b", "#263e59"]
for i, (amt, low, high, color) in enumerate(zip(changes, bottoms, tops, colors)):
    ax.bar(i, abs(float(amt)), bottom=float(low), width=.62, color=color)
    sign = ("−" if amt < 0 else "+") if i in (1, 2) else ""
    ax.annotate(f"{sign}${abs(amt):,.2f}", (i, float(high)), xytext=(0, 7),
                textcoords="offset points", ha="center", color=color, fontsize=11)
for i, value in enumerate([joined, assigned, paid]):
    ax.hlines(float(value), i + .31, i + .69, color="0.45", ls=":", lw=1.4)

ax.set_xticks(range(4), ["Original join", "Remove duplicate\ncounts", "Add unmatched\npayments", "Paid receipts"])
ax.set_ylim(0, 515000)
ax.yaxis.set_major_formatter(StrMethodFormatter("${x:,.0f}"))
ax.spines[["top", "right", "left"]].set_visible(False)
ax.tick_params(length=0, pad=7)
ax.grid(axis="y", color=".9")
ax.set_axisbelow(True)

mpl.rcParams.update({"svg.fonttype": "none", "svg.hashsalt": "results"})
target = root / "images/results.svg"
target.parent.mkdir(exist_ok=True)
fig.savefig(target, bbox_inches="tight", pad_inches=.22, metadata={"Date": None})
