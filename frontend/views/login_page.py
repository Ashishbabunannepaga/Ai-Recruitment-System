

# frontend/views/login_page.py

import streamlit as st

def show_login_page():
    # Custom CSS for the simplified, clickable card login page
    st.markdown("""
        <style>
            .stApp {
                background-color: #f0f2f6; /* Light grey background */
            }
            
            .login-container {
                display: flex;
                flex-direction: column;
                align-items: center;
                justify-content: center;
                text-align: center;
                padding-top: 5rem;
            }
            
            .login-header h1 {
                font-weight: 700;
                font-size: 2.5rem;
                color: #1a202c;
            }
            .login-header p {
                color: #4a5568;
                font-size: 1.1rem;
                margin-bottom: 4rem;
            }
            
            /* Styling the button to act as the entire card */
            .stButton > button {
                /* Card-like appearance */
                background-color: #ffffff;
                border: 1px solid #e2e8f0;
                border-radius: 12px;
                padding: 2.5rem !important; /* Generous padding for a larger click area */
                height: 12rem; /* Fixed height for vertical alignment */
                width: 100%;
                
                /* Text styling within the button */
                color: #2d3748;
                font-size: 1.5rem;
                text-align: center;
                
                /* <<< START OF CHANGE: Restored the bold font weight for the role title >>> */
                font-weight: 700;
                /* <<< END OF CHANGE >>> */

                /* Professional hover effects */
                transition: transform 0.2s ease, box-shadow 0.2s ease, border-color 0.2s ease;
                box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.05), 0 2px 4px -1px rgba(0, 0, 0, 0.05);
            }
            
            .stButton > button:hover {
                transform: translateY(-8px);
                box-shadow: 0 10px 15px -3px rgba(0, 104, 201, 0.1), 0 4px 6px -2px rgba(0, 0, 0, 0.05);
                border-color: var(--primary-color);
                color: var(--primary-color);
            }

            .stButton > button:active {
                /* Provides feedback on click */
                background-color: #e6f3ff; 
            }
        </style>
    """, unsafe_allow_html=True)

    # Main container for the login page content
    with st.container():
        st.markdown("<div class='login-container'>", unsafe_allow_html=True)
        
        st.markdown("<div class='login-header'><h1>AI-Powered Recruitment Hub</h1><p>Please select your role to access the platform.</p></div>", unsafe_allow_html=True)
        
        # Each role is now a single, large button styled as a card
        cols = st.columns(3, gap="large")
        user_groups = {
            "RMG User": "RMG",
            "TAG User": "TAG",
            "Account User": "Account",
        }

        for i, (title, key) in enumerate(user_groups.items()):
            with cols[i]:
                if st.button(title, key=f"login_btn_{key}"):
                    st.session_state.user_group = key
                    st.session_state.logged_in = True
                    st.rerun()

        st.markdown("</div>", unsafe_allow_html=True)
        
        
        
        








