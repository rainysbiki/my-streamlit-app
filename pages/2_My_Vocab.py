import os
import sys
import html

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import streamlit as st
import pandas as pd
from ui_shared import (
    DEFAULT_COMPLETE_COLS,
    init_shared_state,
    inject_shared_css,
    load_auto_saved_vocab,
    render_sidebar,
    save_vocab_book_state,
)

st.set_page_config(
    page_title="My Vocab",
    page_icon="🇪🇸",
    layout="wide",
    initial_sidebar_state="expanded",
)

init_shared_state()
inject_shared_css()
render_sidebar("My vocab")

VOCAB_THEMES = {
    "Classic Red": {"bg": "#FFFFFF", "card_bg": "#FFFDF9", "accent": "#C81D25", "border": "#1F1F1F", "text": "#1F1F1F"},
    "Ocean Blue": {"bg": "#F0F9FF", "card_bg": "#FFFFFF", "accent": "#1D4ED8", "border": "#1D4ED8", "text": "#0F172A"},
    "Warm Cream": {"bg": "#FEFCE8", "card_bg": "#FFFBEB", "accent": "#B45309", "border": "#D97706", "text": "#451A03"},
    "Sage Green": {"bg": "#F0FDF4", "card_bg": "#FFFFFF", "accent": "#15803D", "border": "#15803D", "text": "#14532D"},
    "Soft Lavender": {"bg": "#FAF5FF", "card_bg": "#FFFFFF", "accent": "#7E22CE", "border": "#7E22CE", "text": "#3B0764"},
}

if st.session_state.template_locked:
    st.session_state.vocab_step = "book"


# STEP 1: INTRODUCTION SCREEN
if st.session_state.vocab_step == "intro":
    st.markdown(
        """<div style="text-align:center; padding: 5rem 1rem 2rem 1rem;">
<div style="font-size: clamp(2.6rem, 5.5vw, 4.2rem); font-weight: 900; color: #C81D25; line-height: 1.15; font-style: italic;">Let's build</div>
<div style="font-size: clamp(2.3rem, 5vw, 3.6rem); font-weight: 800; color: #EAB308; line-height: 1.2; font-style: italic;">your own</div>
<div style="font-size: clamp(2.6rem, 5.5vw, 4.2rem); font-weight: 900; color: #C81D25; line-height: 1.15; font-style: italic; margin-bottom: 1.5rem;">Vocabulario Libro!</div>
</div>""",
        unsafe_allow_html=True,
    )
    _, mid_col, _ = st.columns([2, 1, 2])
    with mid_col:
        if st.button("Start", key="vocab_intro_start", type="primary", use_container_width=True):
            st.session_state.vocab_step = "book"
            st.session_state.template_locked = True
            save_vocab_book_state()
            st.rerun()


# STEP 2: MY VOCAB BOOK (COMPLETE TABLE)
else:
    theme = VOCAB_THEMES[st.session_state.vocab_theme]

    top_left, top_right = st.columns([3.0, 1.3], vertical_alignment="center")
    with top_left:
        st.markdown(
            f'<div style="font-size:2.4rem; font-weight:900; color:{theme["accent"]}; font-style:italic; margin:0;">My Vocab book</div>',
            unsafe_allow_html=True,
        )
    with top_right:
        selected_theme = st.selectbox(
            "Theme Color",
            list(VOCAB_THEMES.keys()),
            index=list(VOCAB_THEMES.keys()).index(st.session_state.vocab_theme),
            key="vocab_theme_selector",
            label_visibility="collapsed",
        )
        if selected_theme != st.session_state.vocab_theme:
            st.session_state.vocab_theme = selected_theme
            save_vocab_book_state()
            st.rerun()

    st.markdown(
        f"""<style>
[data-testid="stAppViewContainer"],
[data-testid="stMain"],
[data-testid="stHeader"] {{
    background-color: {theme["bg"]} !important;
}}
</style>""",
        unsafe_allow_html=True,
    )

    def render_vocab_table_card(tables_list, idx):
        tbl = tables_list[idx]
        tid = tbl["id"]

        st.markdown(
            f'<div style="border-left:4px solid {theme["accent"]}; padding:0.35rem 0.75rem; margin:1rem 0 0.5rem 0; display:flex; align-items:center; gap:0.75rem; background:{theme["card_bg"]}; border-radius:0 8px 8px 0;">'
            f'<span style="font-size:1.2rem; font-weight:800; color:{theme["text"]};">{html.escape(str(tbl["title"]))}</span>'
            f'</div>',
            unsafe_allow_html=True,
        )

        if not tbl["ended"]:
            with st.expander("Customize Table (Add / Move / Delete Columns)", expanded=False):
                new_title = st.text_input("Table Title", value=tbl["title"], key=f"complete_title_{tid}")
                if new_title.strip() and new_title != tbl["title"]:
                    tbl["title"] = new_title.strip()

                ac1, ac2 = st.columns([2, 1], vertical_alignment="bottom")
                new_col_name = ac1.text_input("New column name", placeholder="e.g. Synonym, Pronunciation", key=f"complete_newcol_{tid}")
                if ac2.button("Add Column", key=f"complete_addcol_btn_{tid}", use_container_width=True):
                    col_clean = new_col_name.strip()
                    if col_clean and col_clean not in tbl["df"].columns:
                        tbl["df"][col_clean] = ""
                        save_vocab_book_state()
                        st.rerun()
                    elif col_clean in tbl["df"].columns:
                        st.warning("That column already exists.")

                cols = list(tbl["df"].columns)
                if len(cols) > 0:
                    mc1, mc2, mc3, mc4 = st.columns([2, 1, 1, 1], vertical_alignment="bottom")
                    sel_col = mc1.selectbox("Select column to move or delete", cols, key=f"complete_selcol_{tid}")
                    col_pos = cols.index(sel_col)
                    if mc2.button("Move Left", key=f"complete_left_{tid}", use_container_width=True, disabled=(col_pos == 0)):
                        cols[col_pos - 1], cols[col_pos] = cols[col_pos], cols[col_pos - 1]
                        tbl["df"] = tbl["df"][cols]
                        tbl["ver"] = tbl.get("ver", 0) + 1
                        save_vocab_book_state()
                        st.rerun()
                    if mc3.button("Move Right", key=f"complete_right_{tid}", use_container_width=True, disabled=(col_pos == len(cols) - 1)):
                        cols[col_pos + 1], cols[col_pos] = cols[col_pos], cols[col_pos + 1]
                        tbl["df"] = tbl["df"][cols]
                        tbl["ver"] = tbl.get("ver", 0) + 1
                        save_vocab_book_state()
                        st.rerun()
                    if mc4.button("Delete Col", key=f"complete_delcol_{tid}", use_container_width=True, disabled=(len(cols) <= 1)):
                        tbl["df"] = tbl["df"].drop(columns=[sel_col])
                        tbl["ver"] = tbl.get("ver", 0) + 1
                        save_vocab_book_state()
                        st.rerun()

            df_edit = tbl["df"].fillna("").reset_index(drop=True)
            cols_edit = list(df_edit.columns)
            if df_edit.empty:
                df_edit = pd.DataFrame([[""] * len(cols_edit)], columns=cols_edit)
            t_ver = tbl.get("ver", 0)

            updated_rows = []
            with st.container():
                st.markdown('<span class="tense-grid-marker"></span>', unsafe_allow_html=True)
                header_cols = st.columns(len(cols_edit))
                for ci, col_name in enumerate(cols_edit):
                    header_cols[ci].markdown(f"**{col_name}**")

                for ri in range(len(df_edit)):
                    row_cols = st.columns(len(cols_edit))
                    row_dict = {}
                    for ci, col_name in enumerate(cols_edit):
                        cur_val = str(df_edit.iloc[ri][col_name])
                        new_val = row_cols[ci].text_input(
                            f"{col_name}_{ri}",
                            value=cur_val,
                            key=f"complete_cell_{tid}_v{t_ver}_{ri}_{col_name}",
                            label_visibility="collapsed",
                            placeholder="Type here...",
                        )
                        row_dict[col_name] = new_val
                    updated_rows.append(row_dict)

            tbl["df"] = pd.DataFrame(updated_rows, columns=cols_edit)

            st.write("")
            act1, act2, act3, act4, act5 = st.columns([1, 1.15, 1.2, 1.2, 0.9])
            if act1.button("Add Row", key=f"complete_addrow_{tid}", use_container_width=True):
                empty_row = pd.DataFrame([[""] * len(tbl["df"].columns)], columns=tbl["df"].columns)
                tbl["df"] = pd.concat([tbl["df"], empty_row], ignore_index=True)
                save_vocab_book_state()
                st.rerun()
            if act2.button("Remove Row", key=f"complete_delrow_{tid}", use_container_width=True, disabled=(len(tbl["df"]) <= 1)):
                tbl["df"] = tbl["df"].iloc[:-1].reset_index(drop=True)
                save_vocab_book_state()
                st.rerun()
            if act3.button("End This Table", key=f"complete_end_{tid}", type="primary", use_container_width=True):
                tbl["ended"] = True
                save_vocab_book_state()
                st.rerun()
            csv_bytes = tbl["df"].to_csv(index=False).encode("utf-8-sig")
            act4.download_button(
                "Download CSV",
                data=csv_bytes,
                file_name=f"{tbl['title'].lower().replace(' ', '_')}.csv",
                key=f"complete_dl_{tid}",
                use_container_width=True,
            )
            if len(tables_list) > 1:
                if act5.button("Delete", key=f"complete_deltbl_{tid}", use_container_width=True):
                    tables_list.pop(idx)
                    save_vocab_book_state()
                    st.rerun()
        else:
            df_show = tbl["df"].fillna("")
            cols_show = list(df_show.columns)
            th_html = "".join(
                f'<th style="border-top:none;{"border-left:none;" if ci == 0 else ""}{"border-right:none;" if ci == len(cols_show) - 1 else ""}">{html.escape(str(col))}</th>'
                for ci, col in enumerate(cols_show)
            )
            tr_list = []
            for ri, (_, row) in enumerate(df_show.iterrows()):
                is_last = ri == len(df_show) - 1
                td_html = "".join(
                    f'<td style="{"border-bottom:none;" if is_last else ""}{"border-left:none;" if ci == 0 else ""}{"border-right:none;" if ci == len(cols_show) - 1 else ""}">'
                    f'{"<strong>" + html.escape(str(row[col])) + "</strong>" if ci == 0 else html.escape(str(row[col]))}'
                    f'</td>'
                    for ci, col in enumerate(cols_show)
                )
                tr_list.append(f"<tr>{td_html}</tr>")
            ended_table_html = (
                '<div style="border:1.5px solid #1F1F1F; border-radius:10px; overflow-x:auto; margin-bottom:0.75rem; background:#FFFFFF;">'
                '<table class="dark-grid-table" style="border:none; margin-bottom:0;">'
                f'<thead><tr>{th_html}</tr></thead>'
                f'<tbody>{"".join(tr_list)}</tbody>'
                '</table>'
                '</div>'
            )
            st.markdown(ended_table_html, unsafe_allow_html=True)
            f1, f2, f3 = st.columns([1.1, 1.2, 1])
            if f1.button("Reopen Table", key=f"complete_reopen_{tid}", use_container_width=True):
                tbl["ended"] = False
                save_vocab_book_state()
                st.rerun()
            csv_bytes = tbl["df"].to_csv(index=False).encode("utf-8-sig")
            f2.download_button(
                "Download CSV",
                data=csv_bytes,
                file_name=f"{tbl['title'].lower().replace(' ', '_')}.csv",
                key=f"complete_dl_end_{tid}",
                use_container_width=True,
            )
            if len(tables_list) > 1:
                if f3.button("Delete", key=f"complete_deltbl_end_{tid}", use_container_width=True):
                    tables_list.pop(idx)
                    save_vocab_book_state()
                    st.rerun()

    def build_rows_from_saved_vocab(saved_df: pd.DataFrame, target_cols: list[str]) -> pd.DataFrame:
        mapped_rows = []
        for _, r in saved_df.iterrows():
            inf_word = str(r.get("Base Form (Infinitive)", "")).strip() or str(r.get("Word", "")).strip()
            row_dict = {}
            for col in target_cols:
                cl = col.strip().lower()
                if "word" in cl or "vocab" in cl:
                    row_dict[col] = inf_word
                elif "base" in cl or "infinitive" in cl or "v.inf" in cl:
                    row_dict[col] = inf_word
                elif "part of speech" in cl or cl == "pos":
                    row_dict[col] = str(r.get("Part of Speech", ""))
                elif "meaning" in cl or "translation" in cl or "definition" in cl:
                    row_dict[col] = str(r.get("English Meaning", ""))
                else:
                    row_dict[col] = ""
            mapped_rows.append(row_dict)
        return pd.DataFrame(mapped_rows, columns=target_cols)

    st.session_state.auto_saved_vocab = load_auto_saved_vocab()

    if not st.session_state.auto_saved_vocab.empty and st.session_state.complete_tables:
        tbl0_df = st.session_state.complete_tables[0]["df"]
        if "Word" in tbl0_df.columns:
            existing_words = set(tbl0_df["Word"].astype(str).str.strip().tolist())
            saved_inf_series = st.session_state.auto_saved_vocab.apply(
                lambda r: str(r.get("Base Form (Infinitive)", "")).strip() or str(r.get("Word", "")).strip(),
                axis=1,
            )
            new_saved = st.session_state.auto_saved_vocab[~saved_inf_series.isin(existing_words)]
            if not new_saved.empty:
                imported_df = build_rows_from_saved_vocab(new_saved, list(tbl0_df.columns))
                non_empty_tbl0 = tbl0_df[
                    tbl0_df.apply(lambda r: any(str(v).strip() != "" for v in r), axis=1)
                ]
                st.session_state.complete_tables[0]["df"] = pd.concat(
                    [non_empty_tbl0, imported_df], ignore_index=True
                )
                st.session_state.complete_tables[0]["ver"] = st.session_state.complete_tables[0].get("ver", 0) + 1

    for i in range(len(st.session_state.complete_tables)):
        render_vocab_table_card(st.session_state.complete_tables, i)

    st.divider()
    if st.button("Create New Complete Table", key="add_new_complete_tbl", type="primary"):
        new_id = st.session_state.vocab_table_counter
        st.session_state.vocab_table_counter += 1
        st.session_state.complete_tables.append({
            "id": new_id,
            "title": f"Vocab Table {len(st.session_state.complete_tables) + 1}",
            "df": pd.DataFrame([[""] * len(DEFAULT_COMPLETE_COLS)], columns=DEFAULT_COMPLETE_COLS),
            "ended": False,
        })
        save_vocab_book_state()
        st.rerun()

    save_vocab_book_state()
