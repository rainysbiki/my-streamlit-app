import os
import json
import streamlit as st
import pandas as pd


# Persistent Storage ในโฟลเดอร์ data/
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")
AUTO_VOCAB_PATH = os.path.join(DATA_DIR, "auto_saved_vocab.csv")
VOCAB_STATE_PATH = os.path.join(DATA_DIR, "vocab_book_state.json")
AUTO_VOCAB_COLS = ["Word", "Base Form (Infinitive)", "Part of Speech", "English Meaning"]
DEFAULT_COMPLETE_COLS = ["Word", "Part of Speech", "Meaning", "Note"]


@st.cache_resource
def get_gemini_client(api_key: str):
    """สร้าง Gemini API client ครั้งเดียวด้วย @st.cache_resource"""
    from google import genai
    return genai.Client(api_key=api_key.strip())


def load_auto_saved_vocab() -> pd.DataFrame:
    if os.path.exists(AUTO_VOCAB_PATH):
        try:
            df = pd.read_csv(AUTO_VOCAB_PATH, dtype=str, encoding="utf-8-sig").fillna("")
            df.columns = [str(c).lstrip("\ufeff").strip() for c in df.columns]
            for col in AUTO_VOCAB_COLS:
                if col not in df.columns:
                    df[col] = ""
            df = df[AUTO_VOCAB_COLS]
            return df[df["Word"].astype(str).str.strip() != ""].reset_index(drop=True)
        except Exception:
            pass
    return pd.DataFrame(columns=AUTO_VOCAB_COLS)


def save_auto_saved_vocab(df: pd.DataFrame) -> None:
    try:
        os.makedirs(DATA_DIR, exist_ok=True)
        clean_df = df.reindex(columns=AUTO_VOCAB_COLS, fill_value="").fillna("")
        clean_df = clean_df[clean_df["Word"].astype(str).str.strip() != ""].reset_index(drop=True)
        clean_df.to_csv(AUTO_VOCAB_PATH, index=False, encoding="utf-8")
    except Exception:
        pass


def _serialize_tables(tables: list[dict]) -> list[dict]:
    out = []
    for tbl in tables:
        df = tbl["df"].fillna("")
        out.append({
            "id": int(tbl["id"]),
            "title": str(tbl["title"]),
            "columns": [str(c) for c in df.columns],
            "rows": df.astype(str).values.tolist(),
            "ended": bool(tbl.get("ended", False)),
        })
    return out


def _deserialize_tables(raw_tables: list[dict]) -> list[dict]:
    out = []
    for item in raw_tables:
        cols = item.get("columns") or DEFAULT_COMPLETE_COLS
        rows = item.get("rows") or [[""] * len(cols)]
        out.append({
            "id": int(item.get("id", 1)),
            "title": str(item.get("title", "Vocab Table")),
            "df": pd.DataFrame(rows, columns=cols).fillna(""),
            "ended": bool(item.get("ended", False)),
        })
    return out


def load_vocab_book_state() -> dict | None:
    if os.path.exists(VOCAB_STATE_PATH):
        try:
            with open(VOCAB_STATE_PATH, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass
    return None


def get_clean_infinitive(v: dict) -> str:
    base = str(v.get("base_form", "") or "").strip()
    word = str(v.get("word", "") or "").strip()
    if base and base.lower() not in ("-", "n/a", "none", "null"):
        return base
    return word or "-"


def sync_saved_vocab_to_book() -> None:
    """ซิงก์คำศัพท์จาก st.session_state.auto_saved_vocab เข้าตาราง Complete Table 1 ทันที"""
    saved_df = st.session_state.get("auto_saved_vocab")
    tables = st.session_state.get("complete_tables")
    if saved_df is None or saved_df.empty or not tables:
        return

    tbl0 = tables[0]
    tbl0_df = tbl0["df"]
    if "Word" not in tbl0_df.columns:
        return

    existing_words = set(tbl0_df["Word"].astype(str).str.strip().tolist())
    target_cols = list(tbl0_df.columns)
    new_rows = []
    for _, r in saved_df.iterrows():
        inf_word = str(r.get("Base Form (Infinitive)", "") or "").strip()
        if not inf_word or inf_word.lower() in ("-", "n/a", "none", "null"):
            inf_word = str(r.get("Word", "") or "").strip()
        if not inf_word or inf_word in existing_words:
            continue
        existing_words.add(inf_word)
        row_dict = {}
        for col in target_cols:
            cl = col.strip().lower()
            if "word" in cl or "vocab" in cl:
                row_dict[col] = inf_word
            elif "base" in cl or "infinitive" in cl or "v.inf" in cl:
                row_dict[col] = inf_word
            elif "part of speech" in cl or cl == "pos":
                row_dict[col] = str(r.get("Part of Speech", "") or "")
            elif "meaning" in cl or "translation" in cl or "definition" in cl:
                row_dict[col] = str(r.get("English Meaning", "") or "")
            else:
                row_dict[col] = ""
        new_rows.append(row_dict)

    if new_rows:
        imported_df = pd.DataFrame(new_rows, columns=target_cols)
        non_empty_tbl0 = tbl0_df[
            tbl0_df.apply(lambda r: any(str(v).strip() != "" for v in r), axis=1)
        ]
        tbl0["df"] = pd.concat([non_empty_tbl0, imported_df], ignore_index=True)
        tbl0["ver"] = tbl0.get("ver", 0) + 1
        save_vocab_book_state()


def save_vocab_book_state() -> None:
    try:
        os.makedirs(DATA_DIR, exist_ok=True)
        payload = {
            "vocab_step": st.session_state.get("vocab_step", "intro"),
            "template_locked": bool(st.session_state.get("template_locked", False)),
            "vocab_theme": st.session_state.get("vocab_theme", "Classic Red"),
            "vocab_table_counter": int(st.session_state.get("vocab_table_counter", 2)),
            "complete_tables": _serialize_tables(st.session_state.get("complete_tables", [])),
        }
        with open(VOCAB_STATE_PATH, "w", encoding="utf-8") as f:
            json.dump(payload, f, ensure_ascii=False, indent=2)
    except Exception:
        pass


def init_shared_state() -> None:
    if "auto_saved_vocab" not in st.session_state:
        st.session_state.auto_saved_vocab = load_auto_saved_vocab()

    if "decoded_data" not in st.session_state:
        st.session_state.decoded_data = None

    if "decoded_sentence" not in st.session_state:
        st.session_state.decoded_sentence = ""

    if "selected_tense_item" not in st.session_state:
        st.session_state.selected_tense_item = None

    if "vocab_state_loaded" not in st.session_state:
        persisted = load_vocab_book_state()
        if persisted:
            st.session_state.template_locked = bool(persisted.get("template_locked", False))
            st.session_state.vocab_step = "book" if st.session_state.template_locked else persisted.get("vocab_step", "intro")
            st.session_state.vocab_theme = persisted.get("vocab_theme", "Classic Red")
            st.session_state.vocab_table_counter = int(persisted.get("vocab_table_counter", 2))
            loaded_complete = _deserialize_tables(persisted.get("complete_tables", []))
            st.session_state.complete_tables = loaded_complete or [
                {
                    "id": 1,
                    "title": "Vocab Table 1",
                    "df": pd.DataFrame([[""] * len(DEFAULT_COMPLETE_COLS)], columns=DEFAULT_COMPLETE_COLS),
                    "ended": False,
                }
            ]
        else:
            st.session_state.vocab_step = "intro"
            st.session_state.template_locked = False
            st.session_state.vocab_theme = "Classic Red"
            st.session_state.vocab_table_counter = 2
            st.session_state.complete_tables = [
                {
                    "id": 1,
                    "title": "Vocab Table 1",
                    "df": pd.DataFrame([[""] * len(DEFAULT_COMPLETE_COLS)], columns=DEFAULT_COMPLETE_COLS),
                    "ended": False,
                }
            ]
        st.session_state.vocab_state_loaded = True


def inject_shared_css() -> None:
    st.markdown(
        """
        <style>
        /* ซ่อนแถบเมนูอัตโนมัติของ pages/ เพื่อใช้ปุ่ม Sidebar ที่ออกแบบเอง */
        [data-testid="stSidebarNav"] {
            display: none;
        }

        [data-testid="stAppViewContainer"],
        [data-testid="stMain"],
        [data-testid="stHeader"] {
            background-color: #FFFFFF;
            color: #1F1F1F !important;
        }

        /* บังคับสีตัวอักษรเข้มชัดเจนแม้ผู้ใช้เปิด Dark Mode ในเบราว์เซอร์/Streamlit */
        [data-testid="stAppViewContainer"] h1,
        [data-testid="stAppViewContainer"] h2,
        [data-testid="stAppViewContainer"] h3,
        [data-testid="stAppViewContainer"] p,
        [data-testid="stAppViewContainer"] label,
        [data-testid="stAppViewContainer"] [data-testid="stMarkdownContainer"],
        [data-testid="stAppViewContainer"] [data-testid="stCaptionContainer"] {
            color: #1F1F1F;
        }

        [data-testid="stAppViewContainer"] [data-testid="stCaptionContainer"] p {
            color: #4B5563 !important;
        }

        [data-testid="stAppViewContainer"] .stButton > button[kind="secondary"],
        [data-testid="stAppViewContainer"] .stDownloadButton > button {
            background-color: #FFFFFF !important;
            color: #1F1F1F !important;
            border: 1.5px solid #D1D5DB !important;
        }

        [data-testid="stAppViewContainer"] .stButton > button[kind="secondary"]:hover,
        [data-testid="stAppViewContainer"] .stDownloadButton > button:hover {
            background-color: #F3F4F6 !important;
            color: #111111 !important;
            border-color: #1F1F1F !important;
        }

        [data-testid="stAppViewContainer"] .stButton > button[kind="primary"] {
            color: #FFFFFF !important;
        }

        [data-testid="stTextArea"] textarea {
            background-color: #F8FAFC !important;
            color: #1F1F1F !important;
            caret-color: #1F1F1F !important;
        }

        [data-testid="stTextArea"] textarea::placeholder,
        [data-testid="stTextInput"] input::placeholder {
            color: #6B7280 !important;
            opacity: 1 !important;
        }

        [data-testid="stExpander"] {
            background-color: #FFFFFF !important;
            color: #1F1F1F !important;
            border-color: #D1D5DB !important;
        }

        [data-testid="stSelectbox"] [data-baseweb="select"] > div {
            background-color: #FFFFFF !important;
            color: #1F1F1F !important;
        }

        [data-testid="stSidebar"] {
            background-color: #FFFFFF;
            border-right: 2px solid #1F1F1F;
        }

        [data-testid="stSidebar"] [data-testid="stVerticalBlock"] {
            gap: 0.45rem;
        }

        [data-testid="stSidebar"] .stButton > button {
            width: 100%;
            border-radius: 6px;
            border: 1.8px solid #1F1F1F;
            padding: 0.7rem 1rem;
            font-size: 1rem;
            font-weight: 600;
            text-align: left;
            justify-content: flex-start;
            transition: all 0.18s ease;
        }

        [data-testid="stSidebar"] .stButton > button[kind="secondary"] {
            background-color: #FFFFFF;
            color: #1F1F1F;
        }

        [data-testid="stSidebar"] .stButton > button[kind="secondary"]:hover {
            background-color: #F4F6F8;
            border-color: #1F1F1F;
        }

        [data-testid="stSidebar"] .stButton > button[kind="primary"] {
            background-color: #7DF3F5 !important;
            color: #111111 !important;
            border: 2px solid #1F1F1F !important;
        }

        [data-testid="stSidebar"] .stButton > button[kind="primary"]:hover {
            background-color: #66EAEB !important;
            color: #111111 !important;
        }

        .main-wrap {
            padding: 0.5rem 2rem 1rem 0.5rem;
            max-width: 900px;
        }

        .title-spanish {
            font-size: clamp(2.8rem, 5.5vw, 4.2rem) !important;
            font-weight: 900 !important;
            color: #C81D25 !important;
            line-height: 0.96 !important;
            letter-spacing: 0.04em;
            margin: 0 !important;
            padding: 0 !important;
        }

        .title-decoder {
            font-size: clamp(2.8rem, 5.5vw, 4.2rem) !important;
            font-weight: 900 !important;
            color: #EAB308 !important;
            line-height: 0.96 !important;
            letter-spacing: 0.04em;
            margin: 0 0 0.65rem 0 !important;
            padding: 0 !important;
        }

        .hero-tagline {
            font-size: 1.18rem;
            font-weight: 500;
            color: #2346C5 !important;
            line-height: 1.45;
            margin: 0 0 1.4rem 0.15rem;
            max-width: 650px;
        }

        .outline-heading {
            font-size: 1.55rem !important;
            font-weight: 800 !important;
            color: #B91C1C !important;
            margin: 1.25rem 0 0.55rem 0 !important;
            letter-spacing: -0.01em;
        }

        .outline-list {
            list-style: none;
            padding-left: 1.2rem;
            margin: 0 0 1.4rem 0;
        }

        .outline-list li {
            position: relative;
            padding-left: 1.3rem;
            margin-bottom: 0.75rem;
            font-size: 1.08rem;
            line-height: 1.6;
            color: #4A3B00;
        }

        .outline-list li::before {
            content: "•";
            position: absolute;
            left: 0;
            top: -0.05rem;
            color: #EAB308;
            font-size: 1.4rem;
            font-weight: 900;
        }

        .outline-list li strong {
            color: #1F1F1F;
        }

        [data-testid="stTextArea"] label p {
            font-size: 1.25rem !important;
            font-weight: 700 !important;
            margin-bottom: 0.35rem !important;
        }

        [data-testid="stTextArea"] textarea {
            font-size: 1.2rem !important;
            line-height: 1.5 !important;
            padding: 0.9rem 1rem !important;
        }

        [data-testid="stAlertContentSuccess"] p,
        [data-testid="stNotificationContentSuccess"] p {
            font-size: 1.2rem !important;
            line-height: 1.5 !important;
        }

        .dark-grid-table {
            width: 100%;
            border-collapse: collapse;
            background-color: #FFFFFF;
            color: #1F1F1F;
            border: 1.5px solid #1F1F1F;
            margin-bottom: 0.75rem;
            font-size: 0.98rem;
        }

        .dark-grid-table th {
            background-color: #F8FAFC;
            color: #1F1F1F;
            font-weight: 700;
            text-align: left;
            padding: 0.75rem 1rem;
            border: 1.5px solid #1F1F1F;
        }

        .dark-grid-table td {
            padding: 0.75rem 1rem;
            border: 1.5px solid #1F1F1F;
            color: #1F1F1F;
        }

        .dark-grid-table tr:hover td {
            background-color: #F9FAFB;
        }

        .tense-badge {
            display: inline-block;
            background-color: #E0F2FE;
            color: #0369A1;
            border: 1px solid #38BDF8;
            padding: 0.2rem 0.65rem;
            border-radius: 999px;
            font-weight: 600;
            font-size: 0.9rem;
        }

        [data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .tense-grid-marker) {
            border: 1.5px solid #1F1F1F !important;
            border-radius: 10px !important;
            padding: 0 !important;
            gap: 0 !important;
            background-color: #FFFFFF !important;
            overflow: hidden !important;
        }

        [data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .tense-grid-marker) > [data-testid="stElementContainer"]:first-child {
            display: none !important;
        }

        [data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .tense-grid-marker) [data-testid="stHorizontalBlock"] {
            gap: 0 !important;
            border-bottom: 1.5px solid #1F1F1F !important;
            margin: 0 !important;
            padding: 0 !important;
            align-items: stretch !important;
        }

        [data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .tense-grid-marker) > [data-testid="stElementContainer"]:last-child [data-testid="stHorizontalBlock"] {
            border-bottom: none !important;
        }

        [data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .tense-grid-marker) > [data-testid="stElementContainer"]:nth-child(2) [data-testid="stHorizontalBlock"] {
            background-color: #F8FAFC !important;
        }

        [data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .tense-grid-marker) > [data-testid="stElementContainer"]:nth-child(2) [data-testid="stHorizontalBlock"] > div {
            padding: 0.9rem 0.9rem 1.05rem 0.9rem !important;
        }

        [data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .tense-grid-marker) [data-testid="stMarkdownContainer"] {
            margin: 0 !important;
            padding: 0 !important;
        }

        [data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .tense-grid-marker) [data-testid="stHorizontalBlock"] > div {
            border-right: 1.5px solid #1F1F1F !important;
            padding: 0.65rem 0.9rem !important;
            display: flex !important;
            flex-direction: column !important;
            justify-content: center !important;
            align-self: stretch !important;
            box-sizing: border-box !important;
        }

        [data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .tense-grid-marker) [data-testid="stHorizontalBlock"] > div:last-child {
            border-right: none !important;
        }

        [data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .tense-grid-marker) [data-testid="stHorizontalBlock"] > div p {
            margin: 0 !important;
        }

        [data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .tense-grid-marker) [data-testid="stTextInput"],
        [data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .tense-grid-marker) [data-testid="stTextInput"] div,
        [data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .tense-grid-marker) [data-testid="stTextInput"] [data-baseweb="input"],
        [data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .tense-grid-marker) [data-testid="stTextInput"] [data-baseweb="base-input"] {
            border: none !important;
            background: transparent !important;
            background-color: transparent !important;
            box-shadow: none !important;
            padding: 0 !important;
            width: 100% !important;
        }

        [data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .tense-grid-marker) [data-testid="stTextInput"] input {
            padding: 0.35rem 0.25rem !important;
            min-height: 2rem !important;
            width: 100% !important;
            background: transparent !important;
            background-color: transparent !important;
            color: #1F1F1F !important;
            font-size: 0.96rem !important;
            cursor: text !important;
        }

        [data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .tense-grid-marker) [data-testid="stTextInput"] input:hover {
            background: #F8FAFC !important;
            border-radius: 4px !important;
        }

        [data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .tense-grid-marker) [data-testid="stTextInput"] input:focus {
            background: #EFF6FF !important;
            border-radius: 4px !important;
            outline: none !important;
        }

        .footer-credit {
            margin-top: 2.5rem;
            padding-top: 1.2rem;
            border-top: 1px solid #E5E7EB;
            color: #6B7280;
            font-size: 0.9rem;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def render_sidebar(active_page: str) -> None:
    nav_pages = [
        ("Homepage", "app.py"),
        ("Sentence Decoder", "pages/1_Sentence_Decoder.py"),
        ("My vocab", "pages/2_My_Vocab.py"),
    ]
    with st.sidebar:
        st.markdown("<div style='height: 9rem;'></div>", unsafe_allow_html=True)
        for label, target_file in nav_pages:
            is_active = active_page == label
            btn_type = "primary" if is_active else "secondary"
            if st.button(label, key=f"nav_{label}", type=btn_type, use_container_width=True):
                if label == "Sentence Decoder":
                    st.session_state.selected_tense_item = None
                if not is_active:
                    st.switch_page(target_file)
                else:
                    st.rerun()
