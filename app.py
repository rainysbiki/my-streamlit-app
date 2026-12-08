import streamlit as st
from ui_shared import flush_pending_save, init_shared_state, inject_shared_css, render_sidebar

st.set_page_config(
    page_title="Spanish Sentence Decoder",
    page_icon="🇪🇸",
    layout="wide",
    initial_sidebar_state="expanded",
)

init_shared_state()
inject_shared_css()
render_sidebar("Homepage")

# ==========================================
# HOMEPAGE
# ==========================================
homepage_html = """<div class="main-wrap">
<div class="title-spanish">SPANISH</div>
<div class="title-decoder" style="margin-bottom: 0 !important;">SENTENCE</div>
<div class="title-spanish" style="margin-bottom: 0.65rem !important;">DECODER</div>
<p class="hero-tagline">Tools that help you understand more in Spanish sentences.</p>
<div class="outline-heading">- What we provide ?</div>
<ul class="outline-list">
<li><strong>Translate sentences with syntax decoding:</strong> Translate Spanish sentences with in-depth syntax and grammar breakdowns.</li>
<li><strong>Personal vocab notebook:</strong> Save and organize vocabulary collected from the sentences you have decoded.</li>
</ul>
<div class="outline-heading">- Purpose ?</div>
<ul class="outline-list">
<li><strong>Solve translation challenges:</strong> Fix the problem of translating complex Spanish sentence structures.</li>
<li><strong>Be your personal vocab book:</strong> Make learning Spanish easier with an organized, online personal vocabulary notebook.</li>
</ul>
</div>"""
st.markdown(homepage_html, unsafe_allow_html=True)

st.info(
    " **Note:** This tool is suited for intermediate learners or those who already have some fundamental knowledge of Spanish."
)

st.write("")
if st.button("Start Decoding Sentences", type="primary"):
    st.switch_page("pages/1_Sentence_Decoder.py")

st.markdown(
    """<div class="footer-credit"><strong>Made by:</strong> Napasorn Tieamtan &nbsp;|&nbsp; <strong>Student ID:</strong> 6840104422</div>""",
    unsafe_allow_html=True,
)

flush_pending_save()
