import streamlit as st

from scripts.setup import main as setup


@st.cache_resource(show_spinner="Preparing the app, the first start takes a few minutes...")
def prepare():
    """Build the database, PDFs and search index if they are missing."""
    setup()
