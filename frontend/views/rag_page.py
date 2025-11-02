

import streamlit as st
import pandas as pd
import requests
import time
from datetime import date
from config import API_BASE_URL
from .styling import apply_theming
from utils.config_loader import get_column_config, get_column_order

@st.cache_data(ttl=600)
def load_all_jds_for_rag():
    """Loads all JDs once and caches them."""
    try:
        response = requests.get(f"{API_BASE_URL}/jds")
        if response.status_code == 200:
            return pd.DataFrame(response.json())
        else:
            st.error("Could not load JDs for RAG selection.")
            return pd.DataFrame()
    except Exception as e:
        st.error(f"Connection error: {e}")
        return pd.DataFrame()

@st.cache_data(ttl=600)
def load_jd_filter_options_for_rag():
    """Fetches filter options for the JD selector."""
    try:
        response = requests.get(f"{API_BASE_URL}/jds/filters")
        if response.status_code == 200:
            return response.json()
        else:
            return {"designations": [], "skills": []}
    except Exception:
        return {"designations": [], "skills": []}

def show_rag_page():
    apply_theming()
    st.markdown("### AI Matching Assistant (RAG)")
    
    st.info("""
    **Report Mode:** Use the filters to find a Job Description, then select it from the dropdown and click "Get AI Analysis".
    
    **Q&A Mode:** Leave the JD selection blank, type a question in the text area, and click "Get AI Analysis" to query all documents in the system.
    """)

    all_jds_df = load_all_jds_for_rag()
    
    if all_jds_df.empty:
        st.warning("No Job Descriptions have been uploaded to the system yet.")
        return

    with st.container(border=True):
        st.subheader("Find a Job Description")
        filter_options = load_jd_filter_options_for_rag()
        
        filtered_jds = all_jds_df.copy()

        # --- JD Filters ---
        col1, col2, col3 = st.columns(3)
        with col1:
            search_jd = st.text_input("Search by Job Name")
            if search_jd:
                filtered_jds = filtered_jds[filtered_jds['job_name'].str.contains(search_jd, case=False, na=False)]
        with col2:
            selected_designations = st.multiselect("Filter by Designations", options=filter_options.get("designations", []))
            if selected_designations:
                filtered_jds = filtered_jds[filtered_jds['designation'].isin(selected_designations)]
        with col3:
            selected_uploader = st.selectbox("Filter by Uploader", ["All"] + sorted(all_jds_df['uploaded_by_user'].dropna().unique().tolist()))
            if selected_uploader != "All":
                filtered_jds = filtered_jds[filtered_jds['uploaded_by_user'] == selected_uploader]

        # --- JD Selector ---
        if not filtered_jds.empty:
            filtered_jds['display_name'] = filtered_jds.apply(lambda row: f"{row['job_name']} (ID: {row['jd_id']})", axis=1)
            jd_options = pd.Series(filtered_jds.jd_id.values, index=filtered_jds.display_name.values).to_dict()
            
            selected_jd_display = st.selectbox(
                "Select a Job Description for Report Mode:",
                options=[None] + list(jd_options.keys()),
                format_func=lambda x: "Select a JD..." if x is None else x
            )
            jd_id_input = jd_options.get(selected_jd_display)
        else:
            st.warning("No JDs match the current filters.")
            jd_id_input = None
        
        query_input = st.text_area("Or, enter your question for Q&A Mode:", help="Used only if JD selection is blank.")

    if st.button("Get AI Analysis", type="primary"):
        if not query_input and not jd_id_input:
            st.warning("Please select a Job Description OR enter a question.")
            return
        payload = {"query": query_input, "jd_id": jd_id_input}
        with st.spinner("Performing AI Analysis... This may take a few moments."):
            try:
                response = requests.post(f"{API_BASE_URL}/rag_query", json=payload, timeout=300)
                if response.status_code == 200:
                    st.session_state.rag_result = response.json()
                    st.session_state.current_jd_id = jd_id_input
                else:
                    st.error(f"Error from API: {response.status_code} - {response.text}")
                    st.session_state.rag_result = None
            except Exception as e:
                st.error(f"Failed to connect to the backend: {e}")
                st.session_state.rag_result = None

    st.markdown("---")

    if 'rag_result' in st.session_state and st.session_state.rag_result:
        result = st.session_state.rag_result
        current_jd_id = st.session_state.current_jd_id

        if current_jd_id and "matches" in result:
            st.subheader(f"Candidate Analysis Report for JD {current_jd_id}")
            st.markdown(f"**AI Overview:** *{result.get('result', '')}*")
            
            if not result.get("matches"):
                st.warning("No candidate matches could be generated for this report.")
                return

            df = pd.DataFrame(result["matches"])
            df['Select'] = False

            column_mapping = get_column_config('rag_page')
            column_order = get_column_order('rag_page')

            display_df = df.rename(columns=column_mapping)
            columns_to_display = [col for col in column_order if col in display_df.columns]
            
            st.markdown("Select candidates to schedule for an interview:")
            edited_df = st.data_editor(display_df[columns_to_display], disabled=[col for col in display_df.columns if col != "Select"], hide_index=True)

            selected_candidates = edited_df[edited_df.Select]
            
            if not selected_candidates.empty:
                interview_date = st.date_input("Select Interview Date for Selected Candidates", value=date.today())
                if st.button("Schedule Selected Candidates"):
                    original_indices = selected_candidates.index
                    selected_rows = df.loc[original_indices]
                    
                    payload = [{"jd_id": current_jd_id, "resume_id": row["resume_id"], "candidate_name": row["candidate_name"], "interview_date": str(interview_date)} for _, row in selected_rows.iterrows()]
                    try:
                        res = requests.post(f"{API_BASE_URL}/interview/schedule-interviews", json=payload)
                        if res.status_code == 200:
                            st.success("Candidates scheduled! Navigating to Interview Management...")
                            st.session_state.jd_id_for_interview = current_jd_id
                            st.session_state.active_page = "Interview Management"
                            time.sleep(2)
                            st.rerun()
                        else:
                            st.error(f"Failed to schedule: {res.text}")
                    except Exception as e:
                        st.error(f"An error occurred: {e}")

        elif not current_jd_id:
            st.subheader("AI Assistant Answer")
            st.success(result.get("result", "No answer could be generated."))
            
            
            
            





