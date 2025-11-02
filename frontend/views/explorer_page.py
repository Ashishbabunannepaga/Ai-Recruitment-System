


import streamlit as st
import requests
import pandas as pd
from datetime import date
import time
from config import API_BASE_URL
from .styling import apply_theming
from utils.config_loader import get_column_config, get_column_order

@st.cache_data(ttl=600)
def load_filter_options():
    """Fetches unique values for dropdown filters from the backend."""
    try:
        response = requests.get(f"{API_BASE_URL}/explorer/filters")
        if response.status_code == 200:
            return response.json()
        else:
            st.error("Could not load filter options from server.")
            return {"locations": [], "skills": [], "designations": [], "account_teams": [], "project_names": []}
    except Exception as e:
        st.error(f"Connection error while loading filters: {e}")
        return {"locations": [], "skills": [], "designations": [], "account_teams": [], "project_names": []}

def reset_filters():
    """Clears all session state variables related to explorer filters."""
    st.session_state.explorer_skills = []
    st.session_state.explorer_designations = []
    st.session_state.explorer_locations = []
    st.session_state.explorer_exp_years = ""
    st.session_state.explorer_candidate_type = "All"
    st.session_state.explorer_uploaded_by = "All"
    st.session_state.explorer_candidate_name = ""
    st.session_state.explorer_job_name = ""
    st.session_state.explorer_min_score = 0
    # <<< START OF CHANGE: Reset new filters >>>
    st.session_state.explorer_account_team = "All"
    st.session_state.explorer_project_name = "All"
    # <<< END OF CHANGE >>>
    if 'explorer_results' in st.session_state:
        del st.session_state['explorer_results']

def show_explorer_page():
    apply_theming()
    st.markdown("### Matching Explorer")
    st.info("A comprehensive view of all possible candidate and job pairings. Use the filters to discover potential matches.")

    filter_options = load_filter_options()
    
    with st.expander("Advanced Search Filters", expanded=False):
        col1, col2, col3 = st.columns(3)
        with col1:
            selected_skills = st.multiselect("Filter by Skills", options=filter_options.get("skills", []), key="explorer_skills")
            # <<< START OF CHANGE: Add Account Team filter >>>
            selected_account_team = st.selectbox("Filter by Account Team", ["All"] + filter_options.get("account_teams", []), key="explorer_account_team")
            # <<< END OF CHANGE >>>
        with col2:
            selected_designations = st.multiselect("Filter by Job Designation", options=filter_options.get("designations", []), key="explorer_designations")
            # <<< START OF CHANGE: Add Project Name filter >>>
            selected_project_name = st.selectbox("Filter by Project Name", ["All"] + filter_options.get("project_names", []), key="explorer_project_name")
            # <<< END OF CHANGE >>>
        with col3:
            selected_locations = st.multiselect("Filter by Locations", options=filter_options.get("locations", []), key="explorer_locations")
            experience_years = st.text_input("Minimum Experience (e.g., '5')", key="explorer_exp_years")

        col4, col5 = st.columns(2)
        with col4:
            candidate_type = st.selectbox("Candidate Type", ["All", "Insider", "Outsider"], key="explorer_candidate_type")
        with col5:
            uploaded_by = st.selectbox("Uploaded By (Candidate)", ["All", "RMG", "TAG", "Account"], key="explorer_uploaded_by")

        col7, col8 = st.columns(2)
        with col7:
            candidate_name = st.text_input("Search by Candidate Name", key="explorer_candidate_name")
        with col8:
            job_name = st.text_input("Search by Job Title", key="explorer_job_name")

        min_score = st.slider("Minimum AI Match Score", 0, 100, 0, key="explorer_min_score")
    
    col_btn1, col_btn2, col_btn3 = st.columns([1, 1, 5])
    with col_btn1:
        if st.button("Search", type="primary", use_container_width=True):
            # <<< START OF CHANGE: Add new filters to params >>>
            params = {
                "skills": selected_skills, "designations": selected_designations, "locations": selected_locations,
                "experience_years": experience_years, "candidate_type": candidate_type, "uploaded_by_user": uploaded_by,
                "candidate_name": candidate_name, "job_name": job_name, "min_score": min_score,
                "account_team": selected_account_team, "project_name": selected_project_name
            }
            # <<< END OF CHANGE >>>
            active_params = {k: v for k, v in params.items() if v and v not in ["All"]}
            with st.spinner("Fetching all combinations... This may take a moment."):
                try:
                    response = requests.get(f"{API_BASE_URL}/explorer/matches", params=active_params)
                    if response.status_code == 200:
                        st.session_state.explorer_results = pd.DataFrame(response.json())
                    else:
                        st.error(f"Failed to fetch results: {response.text}")
                        st.session_state.explorer_results = pd.DataFrame()
                except Exception as e:
                    st.error(f"Connection Error: {e}")
                    st.session_state.explorer_results = pd.DataFrame()
            st.rerun()

    with col_btn2:
        st.button("Reset Filters", on_click=reset_filters, use_container_width=True)

    if 'explorer_results' not in st.session_state:
        st.info("Click 'Search' to load the master grid of candidates and jobs.")
        return

    st.markdown("### Comprehensive Candidate & Job Grid")
    if st.session_state.explorer_results.empty:
        st.warning("No results found for the selected filters.")
    else:
        df_complete = st.session_state.explorer_results.copy()
        df_complete['Select'] = False
        
        column_mapping = get_column_config('explorer_page')
        column_order = get_column_order('explorer_page')
        
        df_renamed = df_complete.rename(columns=column_mapping)
        
        display_columns = [col for col in column_order if col in df_renamed.columns]
        df_for_display = df_renamed[display_columns]
        
        edited_df = st.data_editor(
            df_for_display, 
            disabled=[col for col in df_for_display.columns if col != "Select"], 
            hide_index=True, 
            use_container_width=True
        )
        selected_rows_display = edited_df[edited_df.Select]

        if not selected_rows_display.empty:
            with st.expander("Schedule Interviews for Selected Candidates", expanded=True):
                interview_date = st.date_input("Select Interview Date", value=date.today())
                if st.button("Schedule Interviews"):
                    selected_indices = selected_rows_display.index
                    complete_selected_rows = df_complete.loc[selected_indices]
                    schedule_payload = complete_selected_rows[['jd_id', 'resume_id', 'candidate_name']].to_dict('records')
                    for record in schedule_payload: 
                        record['interview_date'] = str(interview_date)
                    try:
                        res = requests.post(f"{API_BASE_URL}/interview/schedule-interviews", json=schedule_payload)
                        if res.status_code == 200:
                            st.success("Candidates successfully scheduled!")
                            time.sleep(2)
                            st.rerun()
                        else:
                            st.error(f"Failed to schedule interviews: {res.text}")
                    except Exception as e:
                        st.error(f"An error occurred: {e}")
                        
                        
                        
                        



