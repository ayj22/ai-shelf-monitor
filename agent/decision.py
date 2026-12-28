"""How to correct wrong claims about our products, sized from the answers that were checked."""
from __future__ import annotations

import numpy as np

from agent import core
from agent.decide import Choice, Decision, Input, Test, share_range

WEEKS = 8


def build(result: dict, answers: int) -> Decision:
    ours = core.CATALOG[core.CATALOG["brand"] == core.OWN_BRAND]
    wrong = result["errors"][result["errors"]["product"].isin(ours["product"])]
    about_us = max(1, round(answers * float(result["table"].set_index("brand").loc[core.OWN_BRAND, "in_answers"])))
    bad = wrong["answer_id"].nunique()
    low, mid, high = share_range(bad, about_us)
    profit = float(ours["price"].mean()) * 0.45
    stake = lambda d: d.asks * d.wrong * d.lost * profit                       # profit lost a week to wrong answers
    choices = [Choice("keep", "Leave the answers alone", lambda d: 0.0),
               Choice("report", "Report the wrong answers to the assistants", lambda d: 7 * stake(d) * d.uptake * 0.4 - 300, 300, 14, "Not needed"),
               Choice("feed", "Correct our product data and feeds", lambda d: 6 * stake(d) * d.uptake - 800, 800, 14, "Within a day"),
               Choice("page", "Correct the data and publish a facts page", lambda d: 6 * stake(d) * np.minimum(0.95, d.uptake * 1.35) - 2_600, 2_600, 21, "Within a day")]
    if (wrong["field"] == "price").any():
        choices.append(Choice("match", "Honour the wrong prices", lambda d: WEEKS * stake(d) * 0.7 - 9_000, 9_000, 1, "Hard to undo", "Sells below the approved price"))
    return Decision(
        "shelf", f"How should we correct what AI assistants say about {core.OWN_BRAND}?", "Head of Ecommerce",
        "This week: wrong claims are being shown" if bad else "At the monthly review", f"over {WEEKS} weeks",
        "Shoppers get true facts, for less than the sales being lost",
        [Input("wrong", "Answers about us with a wrong fact", low, mid, high, "share", f"{bad:,} of {about_us:,} answers, checked against the catalogue", 3, ceiling=1.0),
         Input("asks", "Shoppers asking about us each week", 1_800, 4_000, 7_500, "count"),
         Input("lost", "Sales lost per wrong answer", 0.006, 0.02, 0.04, "share", ceiling=1.0),
         Input("uptake", "Wrong answers a correction fixes", 0.25, 0.55, 0.80, "share", ceiling=1.0)],
        choices,
        [Test("asks", "Buy one month of outside data", 700, 7), Test("uptake", "Correct one product and check again", 150, 10), Test("lost", "Ask 200 shoppers", 500, 7)],
        [("Assistants ignore corrections", {"uptake": -2}), ("AI shopping grows fast", {"asks": 2}), ("Shoppers check the facts anyway", {"lost": -2}),
         ("Wrong claims spread", {"wrong": 2.5, "lost": 1})],
        ["Product data", "Facts page", "Reports to assistants"], ["Wrong answers", "Shoppers put off"], "Sales kept",
        ["Assistant updates", "old web pages", "rival claims"],
        ["Every correction matches the catalogue", "Never sell below the approved price"],
        ["A facts page needs an owner, or it goes out of date too."], ["Share of answers with a wrong fact", "Days until a correction shows up"])
