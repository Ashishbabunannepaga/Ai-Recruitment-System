import streamlit as st
import requests
import time
import pandas as pd
from config import API_BASE_URL
from .styling import apply_theming
from utils.config_loader import get_column_config, get_column_order

ACCOUNT_PROJECT_MAP = {"Account Team 1": ["Project 1", "Project 2"], "Account Team 2": ["Project 3", "Project 4"], "Account Team 3": ["Project 5"]}

@st.cache_data(ttl=600)
def load_jd_filter_options():
    """Fetches unique values for JD dropdown filters from the backend."""
    try:
        response = requests.get(f"{API_BASE_URL}/jds/filters")
        if response.status_code == 200:
            return response.json()
        else:
            st.error("Could not load JD filter options.")
            return {"designations": [], "skills": [], "uploaded_by_users": [], "account_teams": [], "project_names": []}
    except Exception as e:
        st.error(f"Connection error loading JD filters: {e}")
        return {"designations": [], "skills": [], "uploaded_by_users": [], "account_teams": [], "project_names": []}

def fetch_jds_with_filters():
    """Fetches JDs from the backend using active filters in session state."""
    # <<< START OF CHANGE: Add new filters to params >>>
    params = {
        "job_name": st.session_state.get("jd_name_filter", ""),
        "skills": st.session_state.get("jd_skills_filter", []),
        "designations": st.session_state.get("jd_designations_filter", []),
        "experience_level": st.session_state.get("jd_exp_filter", ""),
        "uploaded_by_user": st.session_state.get("jd_uploader_filter", "All"),
        "account_team": st.session_state.get("jd_account_team_filter", "All"),
        "project_name": st.session_state.get("jd_project_name_filter", "All")
    }
    # <<< END OF CHANGE >>>
    active_params = {k: v for k, v in params.items() if v and v != "All"}
    
    try:
        with st.spinner("Fetching job descriptions..."):
            response = requests.get(f"{API_BASE_URL}/jds", params=active_params)
            if response.status_code == 200:
                st.session_state.jd_df = pd.DataFrame(response.json())
            else:
                st.session_state.jd_df = pd.DataFrame()
                st.error(f"Failed to fetch JDs: {response.text}")
    except Exception as e:
        st.session_state.jd_df = pd.DataFrame()
        st.error(f"Could not load JDs: {e}")

def format_jd_dict_for_display(data_dict):
    if not isinstance(data_dict, dict) or not data_dict: return "N/A"
    return ", ".join([f"{key}: {value}" for key, value in data_dict.items()])

def show_jd_page():
    apply_theming()
    st.markdown("### Uploaded Job Descriptions")
    
    filter_options = load_jd_filter_options()
    with st.expander("Search and Filter Job Descriptions", expanded=False ):
        col1, col2, col3 = st.columns(3)
        with col1:
            st.text_input("Search by Job Name", key="jd_name_filter")
            st.multiselect("Filter by Skills", options=filter_options.get("skills", []), key="jd_skills_filter")
            # <<< START OF CHANGE: Add Account Team filter >>>
            st.selectbox("Filter by Account Team", ["All"] + filter_options.get("account_teams", []), key="jd_account_team_filter")
            # <<< END OF CHANGE >>>
        with col2:
            st.multiselect("Filter by Designations", options=filter_options.get("designations", []), key="jd_designations_filter")
            st.text_input("Minimum Experience (e.g., '5')", key="jd_exp_filter")
            # <<< START OF CHANGE: Add Project Name filter >>>
            st.selectbox("Filter by Project Name", ["All"] + filter_options.get("project_names", []), key="jd_project_name_filter")
            # <<< END OF CHANGE >>>
        with col3:
            st.selectbox("Uploaded By", ["All"] + filter_options.get("uploaded_by_users", []), key="jd_uploader_filter")
        
        st.write("") # Spacer

        button_cols = st.columns([1, 1, 6])
        with button_cols[0]:
            st.button("Search JDs", on_click=fetch_jds_with_filters, type="primary", use_container_width=True)
        with button_cols[1]:
            if st.button("Clear Filters", use_container_width=True):
                # <<< START OF CHANGE: Add new keys to reset list >>>
                filter_keys = [
                    "jd_name_filter", "jd_skills_filter", "jd_designations_filter",
                    "jd_exp_filter", "jd_uploader_filter", "jd_account_team_filter", "jd_project_name_filter"
                ]
                # <<< END OF CHANGE >>>
                for key in filter_keys:
                    if key in st.session_state:
                        if 'multiselect' in key or 'skills' in key: st.session_state[key] = []
                        elif 'selectbox' in key: st.session_state[key] = "All"
                        else: st.session_state[key] = ""
                fetch_jds_with_filters()
                st.rerun()

    if 'jd_df' not in st.session_state:
        fetch_jds_with_filters()

    tab1, tab2 = st.tabs(["Summary Table", "Expanded Details"])
    if st.button("Refresh JD List", on_click=lambda: st.session_state.pop('jd_df', None)): pass

    with tab1:
        st.subheader("All Job Descriptions")
        if 'jd_df' in st.session_state and not st.session_state.jd_df.empty:
            df = st.session_state.jd_df.copy()
            
            column_mapping = get_column_config('jd_page')
            column_order = get_column_order('jd_page')

            df_renamed = df.rename(columns=column_mapping)
            
            skills_display_name = column_mapping.get('required_skills', 'Required Skills')
            if skills_display_name in df_renamed.columns:
                df_renamed[skills_display_name] = df_renamed[skills_display_name].apply(
                    lambda x: ', '.join(x) if isinstance(x, list) and x else 'N/A'
                )

            display_cols = [col for col in column_order if col in df_renamed.columns]
            st.dataframe(df_renamed[display_cols], use_container_width=True, hide_index=True)
        else:
            st.info("No JDs found for the selected filters.")
            
    with tab2:
        st.subheader("Detailed JD View")
        if 'jd_df' in st.session_state and not st.session_state.jd_df.empty:
            for idx, jd in st.session_state.jd_df.iterrows():
                title = f"{jd.get('job_name', 'N/A')} (ID: {jd.get('jd_id')}) | Status: {jd.get('status', 'N/A')}"
                with st.expander(title):
                    if jd.get('status') == 'Processed':
                        st.markdown(f"""
                            <div class="detail-card">
                                <p style="background-color: #0068c91a; color: var(--primary-color); padding: 10px; border-radius: 5px;">
                                    <strong>AI Classification:</strong> <em>{jd.get('jd_classification', 'N/A')}</em>
                                </p>
                                <div style="display: grid; grid-template-columns: 1fr 1fr; gap: 20px;">
                                    <div>
                                        <strong>Role Tier</strong><br>
                                        <strong>Grade:</strong> {jd.get('grade_level', 'N/A')}<br>
                                        <strong>Designation:</strong> {jd.get('designation', 'N/A')}<br>
                                        <strong>Functional Role:</strong> {jd.get('role', 'N/A')}
                                    </div>
                                    <div>
                                        <strong>Project Details</strong><br>
                                        <strong>Account Team:</strong> {jd.get('account_team', 'N/A')}<br>
                                        <strong>Project:</strong> {jd.get('project_name', 'N/A')}<br>
                                        <strong>Uploaded By:</strong> {jd.get('uploaded_by_user', 'N/A')}
                                    </div>
                                </div>
                                <hr>
                                <strong>Preferences/Requirements:</strong> {format_jd_dict_for_display(jd.get('preferences'))}
                                <hr>
                                <strong>Required Skills:</strong>
                                <p>{', '.join(jd.get('required_skills', [])) if jd.get('required_skills') else 'N/A'}</p>
                                <hr>
                                <strong>Responsibilities:</strong>
                                <p>{jd.get('responsibilities', 'N/A')}</p>
                            </div>
                        """, unsafe_allow_html=True)
                    else:
                        st.info("This JD is still pending analysis.")
        else:
            st.info("No JDs to display.")
    
    st.markdown("### Job Description")

    if "jd_uploader_key_counter" not in st.session_state:
        st.session_state.jd_uploader_key_counter = 0
    if 'jd_preview_data' not in st.session_state:
        st.session_state.jd_preview_data = []

    with st.expander("Upload New Job Descriptions", expanded=False):
        uploader_key = f"jd_uploader_{st.session_state.jd_uploader_key_counter}"
        uploaded_files = st.file_uploader("Select JD files (PDF, DOCX)", type=["pdf", "docx"], accept_multiple_files=True, key=uploader_key)

        for f in uploaded_files:
            if "resume" in f.name.lower():
                st.warning(f"File '{f.name}' might be a resume. Please ensure you are uploading JDs.")

        if st.button("Generate AI Preview"):
            if not uploaded_files:
                st.warning("Please select one or more JD files to preview.")
            else:
                preview_results = []
                with st.spinner("Analyzing JDs for preview..."):
                    for file in uploaded_files:
                        try:
                            res = requests.post(f"{API_BASE_URL}/preview/jd", files={'file': (file.name, file, file.type)}, timeout=90)
                            if res.status_code == 200:
                                data = res.json(); data['filename'] = file.name
                                preview_results.append(data)
                            else:
                                preview_results.append({"filename": file.name, "job_name": f"Error: {res.text}"})
                        except Exception as e:
                            preview_results.append({"filename": file.name, "job_name": f"Connection/Timeout Error: {e}"})
                st.session_state.jd_preview_data = preview_results

        if st.session_state.jd_preview_data:
            st.subheader("Preview of Extracted Data")
            df_preview = pd.DataFrame(st.session_state.jd_preview_data)
            preview_cols = ['filename', 'job_name', 'jd_classification', 'grade_level', 'designation', 'role']
            display_cols = [col for col in preview_cols if col in df_preview.columns]
            st.dataframe(df_preview[display_cols], use_container_width=True, hide_index=True)

        with st.form("jd_submission_form"):
            st.subheader("Select Target and Queue Files")
            selected_team = st.selectbox("Account Team", list(ACCOUNT_PROJECT_MAP.keys()))
            selected_project = st.selectbox("Project", ACCOUNT_PROJECT_MAP.get(selected_team, []))
            submitted = st.form_submit_button("Queue Uploaded JDs for Processing")

            if submitted:
                if not uploaded_files:
                    st.warning("Please select files using the uploader above before queueing.")
                else:
                    files_payload = [('files', (f.name, f.getvalue(), f.type)) for f in uploaded_files]
                    data_payload = {"account_team": selected_team, "project_name": selected_project, "uploaded_by_user": st.session_state.user_group}
                    with st.spinner("Queueing files..."):
                        response = requests.post(f"{API_BASE_URL}/upload_jd", files=files_payload, data=data_payload)
                        if response.status_code == 200:
                            st.success(response.json().get('message'))
                            st.session_state.jd_uploader_key_counter += 1
                            st.session_state.jd_preview_data = []
                            fetch_jds_with_filters() # Refresh data
                            time.sleep(1)
                            st.rerun()
                        else:
                            st.error(f"Upload Failed: {response.text}")
                            
                            
                            
                            