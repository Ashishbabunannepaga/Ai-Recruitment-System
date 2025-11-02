

import streamlit as st
import requests
import pandas as pd
from config import API_BASE_URL
from .styling import apply_theming
from utils.config_loader import get_column_config, get_column_order

def load_list_data():
    if 'selected_df' not in st.session_state:
        try:
            sel_response = requests.get(f"{API_BASE_URL}/interview/final-list/selected")
            st.session_state.selected_df = pd.DataFrame(sel_response.json()) if sel_response.status_code == 200 else pd.DataFrame()
        except Exception as e: st.error(f"Could not load selected list: {e}"); st.session_state.selected_df = pd.DataFrame()
    if 'not_selected_df' not in st.session_state:
        try:
            not_sel_response = requests.get(f"{API_BASE_URL}/interview/final-list/not-selected")
            st.session_state.not_selected_df = pd.DataFrame(not_sel_response.json()) if not_sel_response.status_code == 200 else pd.DataFrame()
        except Exception as e: st.error(f"Could not load not-selected list: {e}"); st.session_state.not_selected_df = pd.DataFrame()

def clear_list_data():
    st.session_state.pop('selected_df', None)
    st.session_state.pop('not_selected_df', None)

def show_lists_page():
    apply_theming()
    st.markdown("### Final Candidate Lists")
    load_list_data()
    if st.button("Refresh Lists", on_click=clear_list_data): pass

    st.markdown("### Final Selected Candidates")
    if 'selected_df' in st.session_state and not st.session_state.selected_df.empty:
        df_sel = st.session_state.selected_df.copy()
        
        filter_cols_sel = st.columns(2)
        with filter_cols_sel[0]: search_selected = st.text_input("Search Selected Candidates", key="search_sel")
        with filter_cols_sel[1]:
            user_groups_sel = ["All"] + sorted(df_sel['uploaded_by_user'].dropna().unique().tolist())
            selected_user_sel = st.selectbox("Filter by Uploader", user_groups_sel, key="user_sel")

        filtered_df_sel = df_sel
        if search_selected: filtered_df_sel = filtered_df_sel[filtered_df_sel.apply(lambda r: r.astype(str).str.contains(search_selected, case=False).any(), axis=1)]
        if selected_user_sel != "All": filtered_df_sel = filtered_df_sel[filtered_df_sel['uploaded_by_user'] == selected_user_sel]
        
        column_mapping_sel = get_column_config('lists_page_selected')
        column_order_sel = get_column_order('lists_page_selected')
        
        display_df_sel = filtered_df_sel.rename(columns=column_mapping_sel)
        display_cols_sel = [col for col in column_order_sel if col in display_df_sel.columns]
        
        st.dataframe(display_df_sel[display_cols_sel], use_container_width=True, hide_index=True)
    else: st.info("No candidates are in the 'Final Selected' list yet.")

    st.markdown("---")
    st.markdown(" ### Not Selected Candidates")
    if 'not_selected_df' in st.session_state and not st.session_state.not_selected_df.empty:
        df_not_sel = st.session_state.not_selected_df.copy()
        
        filter_cols_not_sel = st.columns(2)
        with filter_cols_not_sel[0]: search_not_selected = st.text_input("Search Not Selected", key="search_not_sel")
        with filter_cols_not_sel[1]:
            user_groups_not_sel = ["All"] + sorted(df_not_sel['uploaded_by_user'].dropna().unique().tolist())
            selected_user_not_sel = st.selectbox("Filter by Uploader", user_groups_not_sel, key="user_not_sel")

        filtered_df_not_sel = df_not_sel
        if search_not_selected: filtered_df_not_sel = filtered_df_not_sel[filtered_df_not_sel.apply(lambda r: r.astype(str).str.contains(search_not_selected, case=False).any(), axis=1)]
        if selected_user_not_sel != "All": filtered_df_not_sel = filtered_df_not_sel[filtered_df_not_sel['uploaded_by_user'] == selected_user_not_sel]
        
        column_mapping_not_sel = get_column_config('lists_page_not_selected')
        column_order_not_sel = get_column_order('lists_page_not_selected')
        
        display_df_not_sel = filtered_df_not_sel.rename(columns=column_mapping_not_sel)
        display_cols_not_sel = [col for col in column_order_not_sel if col in display_df_not_sel.columns]

        st.dataframe(display_df_not_sel[display_cols_not_sel], use_container_width=True, hide_index=True)
    else: st.info("No candidates are in the 'Not Selected' list yet.")




