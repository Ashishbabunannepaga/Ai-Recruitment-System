

# frontend/views/interview_page.py

import streamlit as st
import requests
import time
import pandas as pd
from config import API_BASE_URL
from .styling import apply_theming # Ensures styling is applied

def load_interview_data(jd_id):
    """Fetches the latest interview schedule data for a specific JD."""
    if not jd_id:
        st.session_state.interview_data = []
        return
    try:
        response = requests.get(f"{API_BASE_URL}/interview/scheduled-interviews", params={"jd_id": jd_id})
        if response.status_code == 200:
            st.session_state.interview_data = response.json()
        else:
            st.error(f"Failed to load schedule: {response.text}")
            st.session_state.interview_data = []
    except Exception as e:
        st.error(f"Connection Error: {e}")
        st.session_state.interview_data = []

def show_interview_page():
    apply_theming() # This line applies the new CSS fix
    st.markdown("### Interview Management")

    try:
        jds_response = requests.get(f"{API_BASE_URL}/jds")
        if jds_response.status_code == 200:
            all_jds = jds_response.json()
            if not all_jds:
                st.warning("No Job Descriptions have been uploaded to the system yet.")
                return
            
            jd_options = {f"{jd['job_name']} (ID: {jd['jd_id']})": jd['jd_id'] for jd in all_jds}
            
            default_jd_id = st.session_state.get("jd_id_for_interview")
            default_index = 0
            if default_jd_id:
                try:
                    default_index = list(jd_options.values()).index(default_jd_id)
                except ValueError:
                    pass 

            st.subheader("Select an Interview Pipeline")
            selected_jd_display = st.selectbox(
                "Select a Job Description to manage its interview pipeline.",
                options=jd_options.keys(),
                index=default_index,
                key="interview_jd_selector",
                label_visibility="collapsed" # Hides the label to use the subheader instead
            )
            
            selected_jd_id = jd_options[selected_jd_display]

        else:
            st.error("Could not fetch the list of Job Descriptions from the server.")
            return
    except Exception as e:
        st.error(f"Connection Error: {e}")
        return
    
    st.markdown("---")
    
    load_interview_data(selected_jd_id)
    
    selected_jd_details = next((jd for jd in all_jds if jd['jd_id'] == selected_jd_id), {})
    account_team = selected_jd_details.get("account_team", "N/A")
    project_name = selected_jd_details.get("project_name", "N/A")

    st.subheader(f"Pipeline for: {selected_jd_details.get('job_name', '')}")
    st.markdown(f"**Account Team:** `{account_team}` | **Project:** `{project_name}`")

    if st.button("Refresh Schedule"):
        load_interview_data(selected_jd_id)

    scheduled_candidates = st.session_state.get("interview_data", [])

    if not scheduled_candidates:
        st.info("No candidates have been scheduled for this JD yet. A TAG or RMG user can schedule them from the 'Matching Explorer' or 'AI Matching Assistant' pages.")
        return

    status_options = ["Pending", "Passed", "Failed"]

    for cand in scheduled_candidates:
        st.markdown("---")
        st.markdown(f"#### {cand['candidate_name']} (Resume ID: {cand['resume_id']})")
        
        cols = st.columns(3)
        with cols[0]:
            oa_status = st.selectbox("OA Status", status_options, index=status_options.index(cand["oa_status"]), key=f"oa_{cand['resume_id']}_{selected_jd_id}")
        with cols[1]:
            manager_status = st.selectbox("Manager Status", status_options, index=status_options.index(cand["manager_status"]), key=f"mgr_{cand['resume_id']}_{selected_jd_id}")
        with cols[2]:
            hr_status = st.selectbox("HR Status", status_options, index=status_options.index(cand["hr_status"]), key=f"hr_{cand['resume_id']}_{selected_jd_id}")
        
        overall_status = "Scheduled"
        if oa_status == "Failed" or manager_status == "Failed" or hr_status == "Failed":
            overall_status = "Rejected"
        elif oa_status == "Passed" and manager_status == "Passed" and hr_status == "Passed":
            overall_status = "Hired"
        
        if st.button("Update Status", key=f"update_{cand['resume_id']}_{selected_jd_id}"):
            update_payload = {
                "jd_id": selected_jd_id, "resume_id": cand['resume_id'], "oa_status": oa_status,
                "manager_status": manager_status, "hr_status": hr_status, "overall_status": overall_status
            }
            try:
                res = requests.post(f"{API_BASE_URL}/interview/update-interview-status", json=update_payload)
                if res.status_code == 200:
                    st.success(f"Status updated for {cand['candidate_name']}.")
                    load_interview_data(selected_jd_id)
                    time.sleep(1)
                    st.rerun()
                else:
                    st.error(f"Update failed: {res.text}")
            except Exception as e:
                st.error(f"Connection Error: {e}")

