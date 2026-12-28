"""The correction decision is sized from the answers that were checked."""
import pandas as pd

from agent import core, decide, decision


def test_the_share_of_wrong_answers_is_counted_from_the_data():
    frame = core.generate(7)
    r = core.run(frame)
    d = decision.build(r, len(frame))
    own = set(core.CATALOG.loc[core.CATALOG["brand"] == core.OWN_BRAND, "product"])
    bad = r["errors"].loc[r["errors"]["product"].isin(own), "answer_id"].nunique()
    about = frame["answer"].str.contains(core.OWN_BRAND).sum()
    assert d.inputs[0].mid == bad / about and d.inputs[0].low < d.inputs[0].mid < d.inputs[0].high
    assert next(c for c in d.choices if c.key == "match").breaks
    assert decide.solve(d).best.choice.key != "match"


def test_correct_answers_and_answers_without_our_brand_still_work():
    for text in ("The Northgate Trail 2 costs $120 and is waterproof.", "The Harbor Deck Shoe costs $80."):
        frame = pd.DataFrame({"answer_id": range(30), "question": "q", "answer": text})
        d = decision.build(core.run(frame), 30)
        assert d.inputs[0].mid == 0 and "match" not in {c.key for c in d.choices}
        assert decide.solve(d).verdict
