
# frontend/views/interview_process_page.py

import streamlit as st
import requests
from datetime import datetime
from config import API_BASE_URL
from .styling import apply_theming

def show_interview_process_page():
    apply_theming()
    st.markdown("### Live Interview Pipeline")
    
    if 'all_schedules' not in st.session_state:
        st.session_state.all_schedules = []

    if st.button("Refresh Tracker"):
        try:
            response = requests.get(f"{API_BASE_URL}/interview/all-schedules")
            if response.status_code == 200:
                st.session_state.all_schedules = response.json()
            else:
                st.error("Failed to load interview schedules.")
        except Exception as e:
            st.error(f"Connection Error: {e}")

    if not st.session_state.all_schedules:
        st.info("No active interviews to display. Schedule candidates to see the pipeline.")
        return

    schedules = st.session_state.all_schedules
    
    scheduled = [s for s in schedules if s['oa'] == 'Pending']
    oa_round = [s for s in schedules if s['oa'] == 'Passed' and s['manager'] == 'Pending']
    manager_round = [s for s in schedules if s['manager'] == 'Passed' and s['hr'] == 'Pending']
    hr_round = [s for s in schedules if s['hr'] == 'Passed']

    col1, col2, col3, col4 = st.columns(4)
    stages = {
        "Scheduled": (col1, scheduled, "status-scheduled"),
        "OA Round": (col2, oa_round, "status-passed"),
        "Manager Round": (col3, manager_round, "status-passed"),
        "HR Round": (col4, hr_round, "status-passed")
    }

    for stage_name, (column, data, status_class) in stages.items():
        with column:
            st.markdown(f'<div class="kanban-column"><h4>{stage_name} ({len(data)})</h4>', unsafe_allow_html=True)
            if not data:
                st.markdown("<p style='text-align: center; color: var(--light-text-color);'>No candidates in this stage.</p>", unsafe_allow_html=True)
            for item in data:
                date_str = datetime.strptime(item['date'], '%Y-%m-%d').strftime('%b %d, %Y') if stage_name == 'Scheduled' else f'{stage_name} Cleared'
                status_tag = f'<span class="status-tag {status_class}">{date_str}</span>'
                st.markdown(f"""
                    <div class="kanban-card">
                        <p class="candidate-name">👤 {item['candidate']}</p>
                        <p class="job-title">For: {item['job_title']}</p>
                        <p>{status_tag}</p>
                    </div>
                """, unsafe_allow_html=True)
            st.markdown('</div>', unsafe_allow_html=True)
            
            
            




