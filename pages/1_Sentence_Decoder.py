import os
import sys
import html

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import streamlit as st
import pandas as pd
from nlp_logic import decode_spanish_sentence
from ui_shared import (
    flush_pending_save,
    get_clean_infinitive,
    get_gemini_client,
    init_shared_state,
    inject_shared_css,
    queue_save,
    render_sidebar,
    sync_saved_vocab_to_book,
)

st.set_page_config(
    page_title="Sentence Decoder",
    page_icon="🇪🇸",
    layout="wide",
    initial_sidebar_state="expanded",
)

init_shared_state()
inject_shared_css()
render_sidebar("Sentence Decoder")

# ==========================================
# TENSE EXPLANATION & USAGE DETAIL VIEW
# ==========================================
if st.session_state.selected_tense_item is not None:
    item = st.session_state.selected_tense_item
    if st.button("Back to Sentence Decoder"):
        st.session_state.selected_tense_item = None
        st.session_state.scroll_to_tense = True
        st.rerun()

    st.markdown(
        """<div class="main-wrap">
<div class="title-spanish" style="font-size: 2.3rem !important;">TENSE</div>
<div class="title-decoder" style="font-size: 2.3rem !important;">EXPLANATION &amp; USAGE</div>
</div>""",
        unsafe_allow_html=True,
    )

    detail_html = (
        '<table class="dark-grid-table">'
        '<thead><tr>'
        '<th>Verb in Sentence</th>'
        '<th>Base Form (V.inf)</th>'
        '<th>Part of Speech</th>'
        '<th>Tense</th>'
        '</tr></thead>'
        '<tbody><tr>'
        f'<td><strong>{html.escape(str(item.get("conjugated_verb", "-")))}</strong></td>'
        f'<td>{html.escape(str(item.get("base_form", "-")))}</td>'
        f'<td>{html.escape(str(item.get("pos", "-")))}</td>'
        f'<td><span class="tense-badge">{html.escape(str(item.get("tense_name", "-")))}</span></td>'
        '</tr></tbody>'
        '</table>'
    )
    st.markdown(detail_html, unsafe_allow_html=True)

    st.subheader("Usage & Explanation")
    st.info(item.get("usage_context", "No usage explanation available."))

    st.subheader("Example")
    st.success(item.get("example", "No example available."))
    flush_pending_save()
    st.stop()

# ==========================================
# SENTENCE DECODER MAIN VIEW
# ==========================================
st.markdown(
    """<div class="main-wrap">
<div class="title-spanish" style="font-size: 2.6rem !important;">SENTENCE</div>
<div class="title-decoder" style="font-size: 2.6rem !important;">DECODER</div>
<p class="hero-tagline">Enter a Spanish sentence to translate and decode its syntax.</p>
</div>""",
    unsafe_allow_html=True,
)

try:
    api_key = str(st.secrets.get("GEMINI_API_KEY", "")).strip()
except Exception:
    api_key = ""
if not api_key:
    st.caption("Demo Mode (No API Key): Running with sample data from `nlp_logic.py`.")

sentence = st.text_area(
    "Spanish sentence",
    value=st.session_state.decoded_sentence,
    placeholder="e.g. Aunque llueva mañana, iremos al parque.",
    height=140,
)

if st.button("Decode Sentence", type="primary"):
    if not sentence.strip():
        st.warning("Please enter a Spanish sentence first.")
    else:
        with st.spinner("Analyzing translation, syntax, and grammar..."):
            client = get_gemini_client(api_key) if api_key else None
            data = decode_spanish_sentence(sentence, api_key=api_key, client=client)
        st.session_state.decoded_sentence = sentence
        st.session_state.decoded_data = data

if st.session_state.decoded_data is not None:
    data = st.session_state.decoded_data

    # 1. Translation
    st.header("Translation")
    st.success(data["natural_translation"])

    st.divider()

    # 2. Syntax Breakdown
    st.subheader("Syntax Breakdown")
    for chunk in data["syntax_chunks"]:
        role_lower = chunk["syntax_role"].lower()
        badge_bg = "#86EFAC" if "principal" in role_lower else "#7DF3F5"
        rules_html = "".join(
            f'<div style="margin-top:0.65rem;">'
            f'<div style="font-weight:700;color:#1E3A8A;font-size:1.03rem;">{html.escape(str(r["rule"]))}</div>'
            f'<div style="margin-left:1.3rem;margin-top:0.2rem;color:#374151;font-size:0.97rem;">- <em>Example:</em> {html.escape(str(r["example"]))}</div>'
            f'</div>'
            for r in chunk.get("rules", [])
        )
        card_html = (
            f'<div style="border:1.5px solid #1F1F1F;border-radius:10px;padding:1rem 1.25rem;margin-bottom:0.9rem;background:#FFFFFF;">'
            f'<div style="display:flex;flex-wrap:wrap;align-items:center;gap:0.75rem;margin-bottom:0.45rem;">'
            f'<span style="font-size:1.15rem;font-weight:700;color:#1E40AF;">{html.escape(str(chunk["phrase"]))}</span>'
            f'<span style="background:{badge_bg};color:#111111;padding:0.22rem 0.85rem;border-radius:999px;font-weight:700;font-size:0.92rem;">{html.escape(str(chunk["syntax_role"]))}</span>'
            f'</div>'
            f'{rules_html}'
            f'</div>'
        )
        st.markdown(card_html, unsafe_allow_html=True)

    st.divider()

    # 3. Tense & Usage
    st.markdown('<div id="tense-usage-anchor"></div>', unsafe_allow_html=True)
    st.subheader("Tense & Usage Analysis")
    tense_items = data.get("tense_usages", [])
    if tense_items:
        with st.container():
            st.markdown('<span class="tense-grid-marker"></span>', unsafe_allow_html=True)
            h1, h2, h3, h4 = st.columns([1.2, 1.1, 1.2, 1.9])
            h1.markdown("**Verb in Sentence**")
            h2.markdown("**Base Form (V.inf)**")
            h3.markdown("**Part of Speech**")
            h4.markdown("**Tense**")

            for i, item in enumerate(tense_items):
                c1, c2, c3, c4 = st.columns([1.2, 1.1, 1.2, 1.9])
                c1.markdown(f"**{item.get('conjugated_verb', '-')}**")
                c2.write(item.get("base_form", "-"))
                c3.write(item.get("pos", "-"))
                if c4.button(
                    f"{item.get('tense_name', 'Tense')}",
                    key=f"open_tense_{i}",
                    use_container_width=True,
                ):
                    st.session_state.selected_tense_item = item
                    st.rerun()

    if st.session_state.pop("scroll_to_tense", False):
        import streamlit.components.v1 as components
        components.html(
            """
            <script>
            setTimeout(() => {
                const el = window.parent.document.getElementById('tense-usage-anchor');
                if (el) el.scrollIntoView({ behavior: 'instant', block: 'start' });
            }, 100);
            </script>
            """,
            height=0,
        )

    st.divider()

    # 4. Extracted Vocabulary
    vh_left, vh_right = st.columns([3, 1], vertical_alignment="center")
    vh_left.subheader("Extracted Vocabulary")
    vocab_items = data.get("vocabulary", [])
    if vocab_items:
        saved_words_set = set(
            st.session_state.auto_saved_vocab["Word"].astype(str).str.strip().tolist()
        )
        current_words = [get_clean_infinitive(v) for v in vocab_items]
        all_saved = bool(current_words) and all(w in saved_words_set for w in current_words)

        def _handle_save_all(items, words, currently_all_saved):
            if currently_all_saved:
                st.session_state.auto_saved_vocab = st.session_state.auto_saved_vocab[
                    ~st.session_state.auto_saved_vocab["Word"].astype(str).str.strip().isin(words)
                ].reset_index(drop=True)
                queue_save()
                st.toast("Removed all words in this sentence from My vocab.")
            else:
                new_rows = pd.DataFrame(
                    [
                        {
                            "Word": get_clean_infinitive(v),
                            "Base Form (Infinitive)": get_clean_infinitive(v),
                            "Part of Speech": str(v.get("pos", "") or ""),
                            "English Meaning": str(v.get("meaning", "") or ""),
                        }
                        for v in items
                    ]
                )
                st.session_state.auto_saved_vocab = pd.concat(
                    [st.session_state.auto_saved_vocab, new_rows], ignore_index=True
                ).drop_duplicates(subset=["Word"]).reset_index(drop=True)
                sync_saved_vocab_to_book()
                queue_save()
                st.toast("Saved all words to My vocab!")

        def _handle_toggle_single(v_item, inf_word, currently_saved):
            if currently_saved:
                st.session_state.auto_saved_vocab = st.session_state.auto_saved_vocab[
                    st.session_state.auto_saved_vocab["Word"].astype(str).str.strip() != inf_word
                ].reset_index(drop=True)
                queue_save()
                st.toast(f"Removed '{inf_word}' from My vocab.")
            else:
                new_row = pd.DataFrame(
                    [{
                        "Word": inf_word,
                        "Base Form (Infinitive)": inf_word,
                        "Part of Speech": str(v_item.get("pos", "") or ""),
                        "English Meaning": str(v_item.get("meaning", "") or ""),
                    }]
                )
                st.session_state.auto_saved_vocab = pd.concat(
                    [st.session_state.auto_saved_vocab, new_row], ignore_index=True
                ).drop_duplicates(subset=["Word"]).reset_index(drop=True)
                sync_saved_vocab_to_book()
                queue_save()
                st.toast(f"Saved '{inf_word}' to My vocab!")

        vh_right.button(
            "All Saved (Unsave All)" if all_saved else "Save All",
            key="save_all_extracted_vocab",
            type="primary" if all_saved else "secondary",
            use_container_width=True,
            on_click=_handle_save_all,
            args=(vocab_items, current_words, all_saved),
        )

        with st.container():
            st.markdown('<span class="tense-grid-marker"></span>', unsafe_allow_html=True)
            vh1, vh2, vh3, vh4, vh5 = st.columns([1.1, 1.1, 1.2, 1.8, 1.0])
            vh1.markdown("**Word**")
            vh2.markdown("**Base Form (Infinitive)**")
            vh3.markdown("**Part of Speech**")
            vh4.markdown("**English Meaning**")
            vh5.markdown("**Save**")

            for i, v in enumerate(vocab_items):
                word_val = str(v.get("word", "-"))
                inf_val = get_clean_infinitive(v)
                is_saved = inf_val in saved_words_set
                vc1, vc2, vc3, vc4, vc5 = st.columns([1.1, 1.1, 1.2, 1.8, 1.0])
                vc1.markdown(f"**{word_val}**")
                vc2.write(v.get("base_form", "-"))
                vc3.write(v.get("pos", "-"))
                vc4.write(v.get("meaning", "-"))
                vc5.button(
                    "Saved" if is_saved else "Save",
                    key=f"toggle_save_vocab_{i}_{inf_val}",
                    type="primary" if is_saved else "secondary",
                    use_container_width=True,
                    on_click=_handle_toggle_single,
                    args=(v, inf_val, is_saved),
                )

flush_pending_save()
