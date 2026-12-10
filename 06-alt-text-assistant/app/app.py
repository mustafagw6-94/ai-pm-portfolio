"""
Alt-Text Assistant: Streamlit app.

    streamlit run app/app.py

Works without an API key (uses the saved Claude alt text in output/ai_alt_text.csv).
Add a key in the sidebar to have Claude describe an image live.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parent))
import evaluate  # noqa: E402
from checker import issues  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
st.set_page_config(page_title="Alt-Text Assistant", layout="wide")
ISSUE_NAMES = {"looks_like_file_name": "Looks like a file name", "redundant_prefix": "Starts with 'image of'",
               "too_long": "Over 150 characters", "repeats_caption": "Only repeats the caption",
               "too_vague": "Too vague (under 3 words)", "button_without_action": "Button doesn't say what it does"}


@st.cache_data
def load_all():
    summary = evaluate.main()
    return summary, pd.read_csv(ROOT / "output" / "results.csv", keep_default_na=False), \
        pd.read_csv(ROOT / "data" / "answer_key.csv", keep_default_na=False)


summary, df, key = load_all()
b, a = summary["baseline"], summary["ai"]

st.sidebar.title("Alt-Text Assistant")
st.sidebar.caption("Fernway Home is a fictional homeware shop. 30 synthetic images (products, banners, charts, "
                   "button icons and decorations), each with a known answer.")
api_key = st.sidebar.text_input("Anthropic API key (optional)", type="password",
                                help="Only needed to have Claude describe an image live.")

tab_g, tab_cmp, tab_try, tab_blind = st.tabs(["Image gallery", "CMS default vs AI", "Check your own alt text", "Blind spots"])


def verdict(row, m):
    probs = [ISSUE_NAMES[i] for i in row[f"{m}_issues"].split("; ") if i]
    if row[f"{m}_missing"]:
        probs.append("Missing: " + row[f"{m}_missing"])
    return "✅ Good" if not probs else "❌ " + " · ".join(probs)


with tab_g:
    st.header("Every image, both alt texts")
    kind = st.radio("Kind", ["product", "banner", "chart", "icon", "decorative"], horizontal=True)
    for r in df[df.kind == kind].itertuples():
        row = df.loc[r.Index]
        c1, c2 = st.columns([1, 2])
        c1.image(str(ROOT / "data" / "images" / r.file_name))
        c2.markdown(f"**{r.image_id}** · `{r.file_name}` · {r.page}" + (f" · caption: *{r.caption_next_to_image}*" if r.caption_next_to_image else ""))
        c2.markdown(f"**CMS default:** \"{r.base_alt}\"  \n{verdict(row, 'base')}")
        c2.markdown(f"**Claude:** \"{r.ai_alt}\"" + (" *(empty: decorative)*" if r.ai_alt == "" else "") + f"  \n{verdict(row, 'ai')}")
        st.divider()

with tab_cmp:
    st.header("Does AI alt text beat the CMS default?")
    c = st.columns(4)
    n = summary["images"]
    c[0].metric("Good alt text (passes checker and answer key)", f"{a['good_alt_text']} / {n}", f"CMS default: {b['good_alt_text']}", delta_color="off")
    c[1].metric("Passes the accessibility checker", f"{a['passes_checker']} / {n}", f"CMS default: {b['passes_checker']}", delta_color="off")
    c[2].metric("Required details mentioned", f"{a['required_details_mentioned']:.0%}", f"CMS default: {b['required_details_mentioned']:.0%}", delta_color="off")
    c[3].metric("Decorative images left empty", f"{a['good_by_kind']['decorative']} / 4", f"CMS default: {b['good_by_kind']['decorative']}", delta_color="off")
    st.warning("Claude's saved alt text was written in the same session that drew the images, so the AI scores are an "
               "upper bound. Re-run `python app/ai_alt_text.py` with an API key for an independent score.")
    st.subheader("Good alt text by kind of image")
    st.bar_chart(pd.DataFrame({"CMS default": b["good_by_kind"], "Claude": a["good_by_kind"]}), stack=False)
    st.subheader("Checker issues found")
    st.table(pd.DataFrame({"CMS default": pd.Series(b["checker_issues"]), "Claude": pd.Series(a["checker_issues"])})
             .fillna(0).astype(int).rename(index=ISSUE_NAMES))

with tab_try:
    st.header("Check your own alt text")
    iid = st.selectbox("Image", df.image_id, format_func=lambda i: f"{i} · {df.set_index('image_id').file_name[i]}")
    r = df.set_index("image_id").loc[iid]
    st.image(str(ROOT / "data" / "images" / r.file_name), width=400)
    text = st.text_input("Your alt text (leave empty for decorative)", "")
    if st.button("Check"):
        found = issues(text, r.kind, r.page, r.caption_next_to_image)
        k = key.set_index("image_id").loc[iid]
        share, ok, missing = evaluate.key_check(text, k.must_mention, k.should_be_empty == "True" or k.should_be_empty is True)
        st.markdown("**Checker:** " + ("no issues" if not found else ", ".join(ISSUE_NAMES[i] for i in found)))
        st.markdown("**Answer key:** " + ("✅ mentions everything needed" if ok else f"❌ {missing}"))
    if api_key and st.button("Ask Claude"):
        import anthropic
        from ai_alt_text import write_alt
        st.markdown("**Claude:** " + (write_alt(anthropic.Anthropic(api_key=api_key), ROOT / "data" / "images" / r.file_name,
                                                r.page, r.product_name, r.caption_next_to_image) or "*(empty: decorative)*"))

with tab_blind:
    st.header("What the automatic checker can't see")
    w = summary["wrong_colour_test"]
    st.markdown(f"Each of Claude's {w['planted']} product descriptions was given the **wrong colour** "
                f"(e.g. *teal* → *red*). The accessibility checker flagged **{w['caught_by_checker']}** of them: "
                "a well-formed but false description passes every rule. The answer key caught "
                f"{w['caught_by_answer_key']}, but real images have no answer key. That is why a person checks product alt text.")
    st.dataframe(pd.read_csv(ROOT / "output" / "wrong_colour_test.csv"), hide_index=True, width="stretch")
