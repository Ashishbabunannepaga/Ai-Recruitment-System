
# frontend/app.py

import streamlit as st
from config import API_BASE_URL
from views.login_page import show_login_page
from views.resume_page import show_resume_page
from views.jd_page import show_jd_page
from views.interview_page import show_interview_page
from views.lists_page import show_lists_page
from views.rag_page import show_rag_page
from views.interview_process_page import show_interview_process_page
from views.explorer_page import show_explorer_page
# <<< START OF CHANGE: Import the new analytics page view >>>
from views.analytics_page import show_analytics_page
# <<< END OF CHANGE >>>

st.set_page_config(layout="wide")
if "logged_in" not in st.session_state: st.session_state.logged_in = False
if "user_group" not in st.session_state: st.session_state.user_group = None

def main_app():
    st.sidebar.title("Navigation")
    st.sidebar.markdown(f"Welcome, **{st.session_state.user_group} User**")
    st.sidebar.markdown("---")

    user_group = st.session_state.user_group
    
    # <<< START OF CHANGE: Added "Analytics Dashboard" to the main page dictionary >>>
    all_pages = {
        "Analytics Dashboard": show_analytics_page,
        "Job Description View": show_jd_page,
        "Candidate Dashboard": show_resume_page,
        "Matching Explorer": show_explorer_page,
        "AI Matching Assistant": show_rag_page,
        "Interview Management": show_interview_page,
        "Interview Process": show_interview_process_page,
        "Final Lists": show_lists_page,
    }
    # <<< END OF CHANGE >>>

    pages_to_show = {}
    # <<< START OF CHANGE: Granted TAG and RMG users access to the Analytics Dashboard >>>
    if user_group in ["TAG", "RMG"]:
        # The Analytics Dashboard is a high-level overview, so it's placed first.
        pages_to_show["Job Description View"] = all_pages["Job Description View"]
        pages_to_show["Candidate Dashboard"] = all_pages["Candidate Dashboard"]
        pages_to_show["Matching Explorer"] = all_pages["Matching Explorer"]
        pages_to_show["AI Matching Assistant"] = all_pages["AI Matching Assistant"]
        pages_to_show["Interview Process"] = all_pages["Interview Process"]
        pages_to_show["Final Lists"] = all_pages["Final Lists"]
        pages_to_show["Analytics Dashboard"] = all_pages["Analytics Dashboard"]

    # <<< END OF CHANGE >>>
    elif user_group == "Account":
        pages_to_show["Interview Management"] = all_pages["Interview Management"]
        pages_to_show["Interview Process"] = all_pages["Interview Process"]
        pages_to_show["Final Lists"] = all_pages["Final Lists"]

    if 'active_page' not in st.session_state or st.session_state.active_page not in pages_to_show:
        st.session_state.active_page = list(pages_to_show.keys())[0]

    selection = st.sidebar.radio(
        "Go to",
        options=list(pages_to_show.keys()),
        index=list(pages_to_show.keys()).index(st.session_state.active_page),
        key='navigation_radio',
        label_visibility="collapsed",
    )

    if selection != st.session_state.active_page:
        st.session_state.active_page = selection
        st.rerun()
    
    st.sidebar.markdown("---")
    if st.sidebar.button("Logout", use_container_width=True): 
        st.session_state.clear(); 
        st.rerun()

    page_to_show = pages_to_show[st.session_state.active_page]
    page_to_show()

if st.session_state.logged_in:
    main_app()
else:
    show_login_page()
    
    
    
