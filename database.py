
import streamlit as st
from supabase import create_client, Client


def get_supabase() -> Client:

    if "supabase_client" not in st.session_state:

        st.session_state.supabase_client = create_client(
            st.secrets["supabase"]["url"],
            st.secrets["supabase"]["key"]
        )

    return st.session_state.supabase_client
