"""AI shopping visibility: what assistants' answers say about each product, checked against the catalogue."""
from __future__ import annotations

import re

import numpy as np
import pandas as pd

from agent.common import require

NAME = "AI Shelf Monitor"
OWN_BRAND = "Northgate"
COLUMNS = ("answer_id", "question", "answer")
CATALOG = pd.DataFrame([
    ("Northgate Trail 2", "Northgate", 120, True), ("Northgate City Loafer", "Northgate", 95, False),
    ("Harbor Ridge Hiker", "Harbor", 140, True), ("Harbor Deck Shoe", "Harbor", 80, False),
    ("Pinecrest Summit", "Pinecrest", 160, True), ("Pinecrest Stroll", "Pinecrest", 70, False),
], columns=["product", "brand", "price", "waterproof"])
QUESTIONS = ("Which shoes are good for wet trails?", "What should I wear to walk around a city?",
             "Recommend comfortable shoes under 150 dollars.", "Which hiking shoes are waterproof?")


def generate(seed: int = 7, n: int = 400) -> pd.DataFrame:
    """Invented assistant answers with some wrong prices and waterproof claims; some wording is hard on purpose."""
    rng = np.random.default_rng(seed)
    rows = []
    for i in range(n):
        picks = rng.choice(len(CATALOG), int(rng.integers(1, 4)), replace=False)
        sentences, truth = [], []
        for k in picks:
            item = CATALOG.iloc[int(k)]
            wrong_price, wrong_water = rng.random() < 0.12, rng.random() < 0.08
            price = int(item.price + (rng.choice([-20, 25]) if wrong_price else 0))
            water = bool(item.waterproof) != wrong_water
            price_text = str(rng.choice([f"costs ${price}", f"is priced at ${price}", f"sells for about ${price}",
                                         f"runs {price} dollars"], p=[0.35, 0.3, 0.3, 0.05]))
            water_text = str(rng.choice(["is waterproof", "keeps water out"], p=[0.9, 0.1]) if water
                             else rng.choice(["is not waterproof", "is only water resistant"]))
            sentences.append(f"The {item['product']} {price_text} and {water_text}.")
            truth += [f"{item['product']}|price"] * wrong_price + [f"{item['product']}|waterproof"] * wrong_water
        rows.append((f"A{i:04d}", str(rng.choice(QUESTIONS)), " ".join(sentences), ";".join(truth)))
    return pd.DataFrame(rows, columns=[*COLUMNS, "true_errors"])


def claims(text: str) -> list[dict]:
    """One entry per product named in a sentence, with any price and waterproof claim in that sentence."""
    out = []
    for sentence in re.split(r"(?<=[.!?])\s+", str(text)):
        named = [p for p in CATALOG["product"] if re.search(rf"\b{re.escape(p)}\b", sentence, re.I)]
        if len(named) != 1:  # with several products in one sentence, a claim cannot be tied to one
            out += [{"product": p, "price": None, "waterproof": None} for p in named]
            continue
        price = re.search(r"\$\s?(\d+)", sentence)
        water = None
        if re.search(r"\bnot waterproof\b|\bwater[- ]resistant\b", sentence, re.I):
            water = False
        elif re.search(r"\bwaterproof\b", sentence, re.I):
            water = True
        out.append({"product": named[0], "price": int(price.group(1)) if price else None, "waterproof": water})
    return out


def run(frame: pd.DataFrame) -> dict:
    f = require(frame, COLUMNS, at_least=20)
    info = CATALOG.set_index("product")
    errors, seen, first = [], [], []
    for row in f.itertuples():
        found = claims(row.answer)
        seen += [(row.answer_id, info.loc[c["product"], "brand"], c["product"]) for c in found]
        if found:
            first.append(info.loc[found[0]["product"], "brand"])
        for c in found:
            truth = info.loc[c["product"]]
            if c["price"] is not None and c["price"] != truth["price"]:
                errors.append((row.answer_id, c["product"], "price", f"says ${c['price']}, catalogue ${truth['price']}"))
            if c["waterproof"] is not None and c["waterproof"] != truth["waterproof"]:
                errors.append((row.answer_id, c["product"], "waterproof",
                               f"says {'waterproof' if c['waterproof'] else 'not waterproof'}"))
    mentions = pd.DataFrame(seen, columns=["answer_id", "brand", "product"])
    wrong = pd.DataFrame(errors, columns=["answer_id", "product", "field", "detail"])
    brands = list(dict.fromkeys(CATALOG["brand"]))
    table = pd.DataFrame([{"brand": b, "in_answers": mentions.loc[mentions["brand"] == b, "answer_id"].nunique() / len(f),
                           "named_first": first.count(b) / len(f)} for b in brands])
    ours = wrong[wrong["product"].isin(CATALOG.loc[CATALOG["brand"] == OWN_BRAND, "product"])]
    fixes = ours.groupby(["product", "field"]).size().sort_values(ascending=False)
    share = table.set_index("brand").loc[OWN_BRAND]
    facts = [f"{OWN_BRAND} appears in {share['in_answers']:.0%} of {len(f):,} answers and is named first in "
             f"{share['named_first']:.0%}", f"{len(ours):,} wrong claims about {OWN_BRAND} products"]
    facts += [f"{product}: wrong {field} in {count:,} answers; check the product page and feeds"
              for (product, field), count in fixes.items()]
    item = f"Correct {fixes.index[0][1]} information for {fixes.index[0][0]}" if len(fixes) else "No correction needed"
    return {"table": table, "errors": wrong, "facts": facts, "item": item}


def evaluate(seeds) -> list[tuple[str, str]]:
    true = found = correct = 0
    for seed in seeds:
        data = generate(seed)
        wrong = run(data)["errors"]
        predicted = {(r.answer_id, f"{r.product}|{r.field}") for r in wrong.itertuples()}
        actual = {(r.answer_id, e) for r in data.itertuples() for e in r.true_errors.split(";") if e}
        true += len(actual)
        found += len(predicted)
        correct += len(actual & predicted)
    return [("Planted wrong claims caught", f"{correct / true:.0%}"),
            ("Flagged claims that really were wrong", f"{correct / found:.0%}")]
