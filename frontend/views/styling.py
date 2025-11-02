


# frontend/views/styling.py

import streamlit as st

def apply_theming():
    st.markdown("""
        <style>
            @import url('https://fonts.googleapis.com/css2?family=Roboto:wght@300;400;500;700&display=swap');

            /* --- THEME VARIABLES --- */
            :root {
                --font-main: 'Roboto', sans-serif;
                --primary-color: #0068c9;
                --secondary-color: #00b8d4;
                --app-bg-color: #f0f2f6;
                --sidebar-bg-color: #ffffff;
                --content-bg-color: #ffffff;
                --text-color: #3133f;
                --light-text-color: #6a7185;
                --border-color: #e6eaf1;
                --primary-color-light: #e6f3ff;
                --widget-bg-color: #f9fafb; 
            }

            /* --- GENERAL STYLES --- */
            html, body, [class*="st-"] {
                font-family: var(--font-main);
                color: var(--text-color);
            }
            .stApp {
                background-color: var(--app-bg-color);
            }
            h1, h2, .stSubheader, h3, h4 {
                color: var(--text-color) !important;
                font-weight: 500;
            }

            /* --- Main Content Area Styling --- */
            .main .block-container {
                background-color: var(--content-bg-color);
                border-radius: 12px;
                padding: 2rem 2.5rem;
                box-shadow: 0 4px 20px rgba(0,0,0,0.05);
                border: 1px solid var(--border-color);
            }

            /* --- Sidebar & Navigation Styling --- */
            [data-testid="stSidebar"] {
                background-color: var(--sidebar-bg-color);
                border-right: 1px solid var(--border-color);
                padding: 1rem;
            }
            div[data-baseweb="radio"] > div { display: flex; flex-direction: column; width: 100%; }
            div[data-testid="stSidebar"] div.st-emotion-cache-163cm81 { border-radius: 8px; padding: 10px 12px !important; margin: 4px 0; transition: background-color 0.2s ease, color 0.2s ease; }
            div[data-testid="stSidebar"] div.st-emotion-cache-163cm81 input[type="radio"] { display: none; }
            div[data-testid="stSidebar"] div.st-emotion-cache-163cm81 label { width: 100%; cursor: pointer; font-weight: 500; }
            div[data-testid="stSidebar"] div.st-emotion-cache-163cm81:hover { background-color: #f0f2f6; }
            div[data-testid="stSidebar"] div.st-emotion-cache-163cm81:has(input:checked) { background-color: var(--primary-color-light); color: var(--primary-color); font-weight: 700; }
            div[data-testid="stSidebar"] div.st-emotion-cache-163cm81:has(input:checked) label { color: var(--primary-color); }
            
            /* --- WIDGET STYLING --- */
            /* This targets all dropdowns, text inputs, multiselects, date inputs, AND text areas */
            div[data-baseweb="select"] > div,
            div[data-testid="stTextInput"] > div > div,
            div[data-testid="stMultiSelect"] > div > div,
            div[data-testid="stDateInput"] > div > div,
            textarea[data-testid="stTextAreaInput"] {
                background-color: white !important;
                border: 1px solid #d1d5db !important; /* Slightly darker border for clarity */
                border-radius: 8px !important;
                box-shadow: none !important;
            }
            
            /* Style for when any of these widgets are focused (clicked) */
            div[data-baseweb="select"] > div:focus-within,
            div[data-testid="stTextInput"] > div > div:focus-within,
            div[data-testid="stMultiSelect"] > div > div:focus-within,
            div[data-testid="stDateInput"] > div > div:focus-within,
            textarea[data-testid="stTextAreaInput"]:focus {
                 border-color: var(--primary-color) !important;
                 box-shadow: 0 0 0 1px var(--primary-color) !important;
            }

            /* --- EXPANDER STYLING --- */
            .stExpander {
                background-color: var(--widget-bg-color);
                border: 1px solid var(--border-color);
                border-radius: 12px;
                box-shadow: none;
                margin-top: 1rem;
                margin-bottom: 2rem;
            }
            .stExpander header {
                font-size: 1.1em;
                font-weight: 500;
                padding-top: 0.5rem;
                padding-bottom: 0.5rem;
            }
            
            /* --- TAB STYLING (FOLDER EFFECT) --- */
            div[role="tablist"] {
                border-bottom: 2px solid var(--border-color);
                margin-bottom: 1.5rem;
                gap: 4px;
            }
            button[role="tab"] {
                background-color: transparent;
                border: none;
                border-bottom: 2px solid transparent;
                border-radius: 8px 8px 0 0;
                padding: 0.7rem 1.2rem !important;
                font-weight: 500;
                color: var(--light-text-color);
                position: relative;
                top: 2px;
                transition: all 0.2s ease-in-out;
            }
            button[role="tab"]:not([aria-selected="true"]):hover {
                background-color: var(--widget-bg-color);
                color: var(--text-color);
            }
            button[role="tab"][aria-selected="true"] {
                background-color: var(--content-bg-color);
                border: 2px solid var(--border-color);
                border-bottom: 2px solid var(--content-bg-color);
                color: var(--primary-color);
                font-weight: 700;
            }

            /* --- KANBAN BOARD STYLING --- */
            .kanban-column {
                background-color: var(--widget-bg-color); 
                padding: 1rem;
                border-radius: 10px;
                border-top: 4px solid var(--secondary-color);
            }
            .kanban-column h4 {
                color: var(--text-color);
                font-weight: 600;
                text-align: center;
                padding-bottom: 0.5rem;
                margin-bottom: 1rem;
                border-bottom: 2px solid var(--border-color);
            }
            .kanban-card {
                background-color: var(--content-bg-color); 
                border: 1px solid var(--border-color);
                padding: 1rem;
                border-radius: 8px;
                margin-bottom: 1rem;
                box-shadow: 0 2px 4px rgba(0,0,0,0.05);
                transition: all 0.2s ease-in-out;
            }
            .kanban-card:hover {
                transform: translateY(-3px) scale(1.02);
                box-shadow: 0 8px 16px rgba(0,0,0,0.1);
                border-left: 3px solid var(--primary-color);
            }
            .kanban-card p { margin-bottom: 4px; color: var(--light-text-color); }
            .kanban-card .candidate-name { font-weight: 600; color: var(--text-color); font-size: 1.1em; }
            .kanban-card .job-title { font-style: italic; }
            .kanban-card .status-tag { 
                padding: 3px 8px; 
                border-radius: 5px; 
                font-size: 0.8em; 
                font-weight: 600;
            }
            .status-passed { background-color: #28a74520; color: #28a745; }
            .status-scheduled { background-color: #0068c920; color: #0068c9; }

            /* --- TABLE STYLING --- */
            .stDataFrame, .stDataEditor {
                border: 1px solid var(--border-color);
                border-radius: 10px;
            }
            .stDataFrame th, .stDataEditor th {
                background-color: var(--primary-color) !important;
                color: white !important;
            }

            /* --- BUTTON STYLING --- */
            .stButton > button {
                border-radius: 8px;
                border: none;
                color: white;
                background-image: linear-gradient(45deg, var(--secondary-color) 0%, var(--primary-color) 100%);
            }
        </style>
    """, unsafe_allow_html=True)
    
    
    


