"""Shape and gentle motion only. Colors come from Streamlit, so text stays readable."""
import streamlit as st

CSS = """<style>
.stButton button {border-radius:10px; transition:transform .19s ease-out}
.stButton button p {white-space:normal}
.stButton button:hover {transform:scale(1.02)}
[data-testid="stChatMessage"], [data-testid="stMetric"] {border-radius:14px}
.block-container {animation:enter .25s ease-out}
@keyframes enter {from{opacity:0; transform:translateY(5px)}}
@media (prefers-reduced-motion: reduce) {
  .block-container {animation:none}
  .stButton button:hover {transform:none}
}
</style>"""

def apply():
    st.markdown(CSS, unsafe_allow_html=True)