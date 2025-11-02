


import streamlit as st
import requests
import time
import pandas as pd
from config import API_BASE_URL
from .styling import apply_theming
from utils.config_loader import get_column_config, get_column_order

def format_dict_for_display(data_dict):
    if not isinstance(data_dict, dict) or not data_dict: return "N/A"
    return ", ".join([f"{key}: {value}" for key, value in data_dict.items()])

@st.cache_data(ttl=600)
def load_candidate_filter_options():
    """Fetches unique values for filters from the backend."""
    try:
        response = requests.get(f"{API_BASE_URL}/explorer/filters")
        if response.status_code == 200:
            return response.json()
        else:
            st.error("Could not load filter options from server.")
            return {"locations": [], "skills": [], "designations": []}
    except Exception as e:
        st.error(f"Connection error while loading filters: {e}")
        return {"locations": [], "skills": [], "designations": []}

def fetch_candidates_with_filters():
    """Fetches candidates from the backend using active filters in session state."""
    params = {
        "skills": st.session_state.get("candidate_skills_filter", []),
        "designations": st.session_state.get("candidate_designations_filter", []),
        "locations": st.session_state.get("candidate_locations_filter", []),
        "experience_years": st.session_state.get("candidate_exp_filter", ""),
        "candidate_type": st.session_state.get("candidate_type_filter", "All"),
        "uploaded_by_user": st.session_state.get("candidate_uploader_filter", "All"),
        "name": st.session_state.get("candidate_name_filter", ""),
        "status": st.session_state.get("candidate_status_filter", "Any"),
    }
    active_params = {k: v for k, v in params.items() if v and v not in ["Any", "All"]}

    try:
        with st.spinner("Fetching candidates..."):
            response = requests.get(f"{API_BASE_URL}/candidates", params=active_params)
            if response.status_code == 200:
                st.session_state.candidate_df = pd.DataFrame(response.json())
            else:
                st.session_state.candidate_df = pd.DataFrame()
                st.error(f"Failed to load candidates: {response.text}")
    except Exception as e:
        st.session_state.candidate_df = pd.DataFrame()
        st.error(f"Connection Error while fetching candidates: {e}")

# --- Main Page Function ---
def show_resume_page():
    apply_theming()

    st.markdown("### Candidate Pool")
    
    filter_options = load_candidate_filter_options()
    with st.expander("Search and Filter Candidates", expanded=False):
        col1, col2, col3 = st.columns(3)
        with col1:
            st.multiselect("Filter by Skills", options=filter_options.get("skills", []), key="candidate_skills_filter")
            st.selectbox("Candidate Type", ["All", "Insider", "Outsider"], key="candidate_type_filter")
        with col2:
            st.multiselect("Filter by Designations", options=filter_options.get("designations", []), key="candidate_designations_filter")
            st.selectbox("Uploaded By", ["All", "RMG", "TAG", "Account"], key="candidate_uploader_filter")
        with col3:
            st.multiselect("Filter by Locations", options=filter_options.get("locations", []), key="candidate_locations_filter")
            st.text_input("Minimum Experience (e.g., '5')", key="candidate_exp_filter")

        st.text_input("Search by Candidate Name", key="candidate_name_filter")
        
        st.write("") # Spacer
        
        button_cols = st.columns([1, 1, 6])
        with button_cols[0]:
            st.button("Search Candidates ", on_click=fetch_candidates_with_filters, type="primary", use_container_width=True)
        with button_cols[1]:
            if st.button("Clear Filters", use_container_width=True):
                filter_keys = [
                    "candidate_skills_filter", "candidate_designations_filter", "candidate_locations_filter",
                    "candidate_exp_filter", "candidate_type_filter", "candidate_uploader_filter",
                    "candidate_name_filter", "candidate_status_filter"
                ]
                for key in filter_keys:
                    if key in st.session_state:
                        if 'multiselect' in key or 'skills' in key: st.session_state[key] = []
                        elif 'selectbox' in key: st.session_state[key] = "All"
                        else: st.session_state[key] = ""
                fetch_candidates_with_filters()
                st.rerun()

    if 'candidate_df' not in st.session_state:
        fetch_candidates_with_filters()

    tab1, tab2 = st.tabs(["Summary Table", "Expanded Details"])
    if st.button("Refresh Candidate List", on_click=lambda: st.session_state.pop('candidate_df', None)): pass

    with tab1:
        if 'candidate_df' in st.session_state and not st.session_state.candidate_df.empty:
            df = st.session_state.candidate_df.copy()
            
            column_mapping = get_column_config('resume_page')
            column_order = get_column_order('resume_page')
            
            df_renamed = df.rename(columns=column_mapping)

            skills_display_name = column_mapping.get('technical_skills', 'Top Skills')
            if skills_display_name in df_renamed.columns:
                df_renamed[skills_display_name] = df_renamed[skills_display_name].apply(
                    lambda x: ', '.join(x) if isinstance(x, list) and x else 'N/A'
                )
            
            display_columns = [col for col in column_order if col in df_renamed.columns]
            st.dataframe(df_renamed[display_columns], use_container_width=True, hide_index=True)
        else:
            st.info("No candidates found for the selected filters.")
            
    with tab2:
        if 'candidate_df' in st.session_state and not st.session_state.candidate_df.empty:
             for idx, cand in st.session_state.candidate_df.iterrows():
                with st.expander(f"{cand.get('name', 'N/A')} ({cand.get('designation', 'N/A')}) | Status: {cand.get('status','N/A')}"):
                    if cand.get('status') == 'Processed':
                        st.markdown(f"""
                            <div class="detail-card">
                                <div style="display: flex; justify-content: space-between; align-items: flex-start;">
                                    <div>
                                        <p style="font-size: 1.2em; margin-bottom: 5px;"><strong>{cand.get('name', 'N/A')}</strong></p>
                                        <p style="color: var(--light-text-color); margin: 0;">ID: {cand.get('employee_id', 'N/A')} | Uploaded by: {cand.get('uploaded_by_user', 'N/A')}</p>
                                    </div>
                                    <div style="text-align: right;">
                                        <span style="background-color: var(--secondary-color); color: white; padding: 5px 10px; border-radius: 15px; font-weight: 500;">{cand.get('role', 'N/A')}</span>
                                    </div>
                                </div>
                                <hr>
                                <div style="display: grid; grid-template-columns: 1fr 1fr; gap: 20px;">
                                    <div>
                                        <strong>Professional Tier</strong><br>
                                        <strong>Grade:</strong> {cand.get('grade_level', 'N/A')}<br>
                                        <strong>Designation:</strong> {cand.get('designation', 'N/A')}<br>
                                        <strong>Experience:</strong> {cand.get('experience_years', 'N/A')}
                                    </div>
                                    <div>
                                        <strong>Location & Preferences</strong><br>
                                        <strong>Current Location:</strong> {cand.get('location', 'N/A')}<br>
                                        <strong>Relocation:</strong> {cand.get('relocation_status', 'N/A')}<br>
                                        <strong>Preferences:</strong> {format_dict_for_display(cand.get('preferences'))}
                                    </div>
                                </div>
                                <hr>
                                <strong>Key Accomplishments:</strong>
                                <ul>{''.join([f'<li>{acc}</li>' for acc in cand.get('key_accomplishments', []) if acc])}</ul>
                                <hr>
                                <strong>Skills:</strong><br>
                                {'<strong>Technical:</strong> ' + ', '.join(cand.get('technical_skills', [])) if cand.get('technical_skills') else ''}<br>
                                {'<strong>Traction:</strong> ' + ', '.join(cand.get('traction_skills', [])) if cand.get('traction_skills') else ''}
                            </div>
                        """, unsafe_allow_html=True)
                    else:
                        st.info("This resume is still pending analysis.")
        else:
            st.info("No candidates to display.")
            
    st.markdown("### Candidate Dashboard")

    if "resume_uploader_key_counter" not in st.session_state:
        st.session_state.resume_uploader_key_counter = 0
    if 'resume_preview_data' not in st.session_state:
        st.session_state.resume_preview_data = []

    with st.expander("Upload New Resumes", expanded=False):
        uploader_key = f"resume_uploader_{st.session_state.resume_uploader_key_counter}"
        uploaded_files = st.file_uploader(
            "Select resume files (PDF, DOCX)", type=["pdf", "docx"], accept_multiple_files=True, key=uploader_key
        )
        if st.button("Generate AI Preview"):
            if not uploaded_files:
                st.warning("Please select files to preview.")
            else:
                preview_results = []
                with st.spinner("Analyzing resumes for preview... This may take a moment."):
                    for file in uploaded_files:
                        files_for_upload = {'file': (file.name, file, file.type)}
                        try:
                            res = requests.post(f"{API_BASE_URL}/preview/resume", files=files_for_upload, timeout=90)
                            if res.status_code == 200:
                                data = res.json(); data['filename'] = file.name
                                preview_results.append(data)
                            else:
                                preview_results.append({"filename": file.name, "name": f"Error: {res.text}"})
                        except Exception as e:
                            preview_results.append({"filename": file.name, "name": f"Connection/Timeout Error: {e}"})
                st.session_state.resume_preview_data = preview_results

        if st.session_state.resume_preview_data:
            st.subheader("Preview of Extracted Data")
            df_preview = pd.DataFrame(st.session_state.resume_preview_data)
            preview_cols = ['filename', 'name', 'grade_level', 'designation', 'role', 'experience_years', 'location']
            display_cols = [col for col in preview_cols if col in df_preview.columns]
            st.dataframe(df_preview[display_cols], use_container_width=True, hide_index=True)

        with st.form("resume_submission_form"):
            st.info("The files you selected in the uploader above will be queued. Click the button to confirm.")
            submitted = st.form_submit_button("Queue Uploaded Resumes for Processing")
            if submitted:
                if not uploaded_files:
                    st.warning("Please select files using the uploader above before queueing.")
                else:
                    files_payload = [('files', (f.name, f.getvalue(), f.type)) for f in uploaded_files]
                    data_payload = {"source": st.session_state.user_group, "uploaded_by_user": st.session_state.user_group}
                    with st.spinner("Queueing files..."):
                        try:
                            res = requests.post(f"{API_BASE_URL}/upload_resume", files=files_payload, data=data_payload)
                            if res.status_code == 200:
                                st.success(res.json().get('message'))
                                st.session_state.resume_uploader_key_counter += 1
                                st.session_state.resume_preview_data = []
                                fetch_candidates_with_filters() # Refresh data
                                time.sleep(1)
                                st.rerun()
                            else:
                                st.error(f"Upload Failed: {res.json().get('detail', res.text)}")
                        except Exception as e:
                            st.error(f"Connection Error during upload: {e}")
                            
                            
                            
                            
                            












