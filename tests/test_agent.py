import pytest

from agent import common, core
from agent.common import DataError


def test_claims_are_read_from_a_sentence():
    assert core.claims("The Northgate Trail 2 costs $99 and is not waterproof.") == [
        {"product": "Northgate Trail 2", "price": 99, "waterproof": False}]


def test_every_flag_is_a_real_error():
    data = core.generate(7)
    actual = {(r.answer_id, e) for r in data.itertuples() for e in r.true_errors.split(";") if e}
    flagged = {(r.answer_id, f"{r.product}|{r.field}") for r in core.run(data)["errors"].itertuples()}
    assert flagged and flagged <= actual


def test_missing_columns_are_refused():
    with pytest.raises(DataError):
        core.run(core.generate(7).drop(columns="answer"))


class Fake:
    def __init__(self, headline):
        self.headline = headline

    def ask_json(self, *_):
        return {"headline": self.headline, "points": []}


def test_brief_rejects_invented_figures():
    assert common.brief(Fake("Sales rose 999%"), ["Sales were 5"])["source"] == "template"
    assert common.brief(Fake("Sales were 5"), ["Sales were 5"])["source"] == "model"


def test_a_decision_needs_a_name_and_a_reason_to_reject(tmp_path):
    log = tmp_path / "log.jsonl"
    for decision, who in (("approved", " "), ("rejected", "Sam")):
        with pytest.raises(ValueError):
            common.record("a", "item", decision, who, "", log)
    common.record("a", "item", "approved", "Sam", "", log)
    assert len(common.history("a", log)) == 1
