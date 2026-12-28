"""Streamlit app: `make app`."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import altair as alt  # noqa: E402
import pandas as pd  # noqa: E402
import streamlit as st  # noqa: E402

from agent import board, chat, core, decision, look, ui  # noqa: E402
from agent.common import DataError  # noqa: E402
from agent.notes import NOTES, PROBLEM, tip  # noqa: E402

st.set_page_config(page_title=core.NAME, page_icon="🔎", layout="wide")
ui.load_env()
look.hero("Brand AI Shelf Monitor", "What shoppers are being told about your products, and where it is wrong.", PROBLEM)
scout = st.container()
frame = ui.data(st.cache_data(core.generate))
try:
    result = st.cache_data(core.run)(frame)
except (DataError, ValueError) as exc:
    st.error(str(exc))
    st.stop()

errors, table = result["errors"], result["table"]
ours = core.CATALOG[core.CATALOG["brand"] == core.OWN_BRAND]

decide_tab, explore_tab = st.tabs(["Decide", "Explore the data"])
with decide_tab:
    solved = board.board(decision.build(result, len(frame)))

with explore_tab:
    left, right = st.columns([2, 3])
    with left:
        st.subheader("Share of answers", help=tip("Share of answers"))
        shares = table.melt("brand", var_name="measure", value_name="share").replace(
            {"in_answers": "Mentioned", "named_first": "Named first"})
        bars = alt.Chart(shares).encode(y=alt.Y("brand:N", title=None, sort=list(table["brand"])),
                                        yOffset="measure:N",
                                        x=alt.X("share:Q", title=None, axis=alt.Axis(format="%"), scale=alt.Scale(domain=[0, 1])))
        st.altair_chart((bars.mark_bar(cornerRadiusEnd=4).encode(
            color=alt.Color("measure:N", title=None, scale=alt.Scale(range=["#c9c2be", "#d93a10"]),
                            legend=alt.Legend(orient="bottom")))
            + bars.mark_text(align="left", dx=4, color="#140e0c").encode(text=alt.Text("share:Q", format=".0%"))
        ).properties(height=260), width="stretch")
    with right:
        st.subheader("Your product report cards", help=tip("Your product report cards"))
        figures = {}
        for column, item in zip(st.columns(len(ours)), ours.itertuples()):
            mentions = int(frame["answer"].str.contains(item.product, case=False, regex=False).sum())
            wrong = errors[errors["product"] == item.product]
            card = column.container(border=True)
            card.markdown(f"**{item.product}**")
            card.caption(ui.md(f"${item.price} · {'waterproof' if item.waterproof else 'not waterproof'}"))
            counts = {"Answers mentioning it": mentions, "Wrong price": (wrong["field"] == "price").sum(),
                      "Wrong waterproof claim": (wrong["field"] == "waterproof").sum()}
            for label, count in counts.items():
                card.metric(label, f"{count:,}", help=tip(label))
                figures[f"{item.product}: {label}"] = f"{count:,}"

    st.subheader("Read the answers that got it wrong", help=tip("Read the answers that got it wrong"))
    flagged = errors[errors["product"].isin(ours["product"])]
    if flagged.empty:
        st.success("No wrong claim found about your products.")
    else:
        product = st.selectbox("Product", sorted(flagged["product"].unique()))
        rows = flagged[flagged["product"] == product]
        ids = list(dict.fromkeys(rows["answer_id"]))
        answer_id = st.selectbox(f"Answer ({len(ids):,} with a mistake)", ids)
        answer = frame[frame["answer_id"].astype(str) == str(answer_id)].iloc[0]
        box = st.container(border=True)
        box.caption(f"Question: {answer['question']}")
        parts = []
        for sentence in str(answer["answer"]).replace("? ", "?\n").replace("! ", "!\n").replace(". ", ".\n").split("\n"):
            parts.append(f":red-background[{ui.md(sentence)}]" if product.lower() in sentence.lower() else ui.md(sentence))
        box.markdown(" ".join(parts))
        for row in rows[rows["answer_id"] == answer_id].itertuples():
            box.error(ui.md(f"Wrong {row.field}: {row.detail}"))

    st.divider()
    left, right = st.columns(2)
    with left:
        st.subheader("Brief", help=tip("Brief"))
        ui.brief(result)
    with right:
        st.subheader("Corrections to make", help=tip("Corrections to make"))
        st.caption("Every wrong claim found, about any brand, with what the catalogue says.")
        st.download_button("Download every wrong claim", ui.csv(errors), "wrong_claims.csv")

with scout:
    chat.render(solved, NOTES, figures, PROBLEM, result["facts"], ui.connect())
