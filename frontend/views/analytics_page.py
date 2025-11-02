# frontend/views/analytics_page.py

import streamlit as st
import requests
import pandas as pd
import plotly.express as px
from config import API_BASE_URL
from .styling import apply_theming

# Helper to create consistent pie charts
def create_pie_chart(data_dict, title, hole=0.4):
    if not data_dict:
        return None
    df = pd.DataFrame(list(data_dict.items()), columns=['Category', 'Count'])
    fig = px.pie(df, names='Category', values='Count', title=title, hole=hole)
    fig.update_traces(textposition='inside', textinfo='percent+label')
    fig.update_layout(showlegend=False, title_x=0.5) # Center title
    return fig

def show_analytics_page():
    apply_theming()
    st.markdown("### Analytics Dashboard")

    try:
        response = requests.get(f"{API_BASE_URL}/analytics/dashboard-summary")
        if response.status_code != 200:
            st.error("Could not load analytics data from the server.")
            return
        data = response.json()
    except Exception as e:
        st.error(f"Connection Error: Failed to fetch analytics data. Please ensure the backend is running. Details: {e}")
        return

    tab1, tab2, tab3, tab4 = st.tabs(["AI Analyst Chat", "Candidate Insights", "Job Insights","Hiring Overview"])

    with tab1:
        st.subheader("Interactive AI Analyst")
        st.info("Ask questions in plain English to get custom insights from the recruitment data. Choose your analyst:")

        analyst_type = st.radio(
            "Select Analyst Type",
            ["**DataFrame Analyst** (Powerful, for deep analysis & charts)","**SQL Analyst** (Fast, for entire database)"],
            horizontal=True, label_visibility="collapsed"
        )
        
        if "**DataFrame Analyst**" in analyst_type:
            st.markdown("The **DataFrame Analyst** can perform complex calculations, correlations, and even generate plots. It works on a curated snapshot of your data.")
            endpoint = "/analytics/dataframe-query"
            query_key = "df_analyst_query"
            example_query = "What is the average match score for hired vs not scheduled candidates?"
            
        else:
            st.markdown("The **SQL Analyst** is best for quick lookups, counts, and lists across all data. It queries the database directly.")
            endpoint = "/analytics/query"
            query_key = "sql_analyst_query"
            example_query = "List the top 5 hired candidates by their match score"


        query = st.text_area(f"Example: '{example_query}'", key=query_key)

        if st.button("Get Answer", key=f"btn_{query_key}"):
            if not query:
                st.warning("Please enter a question.")
            else:
                with st.spinner("The AI Analyst is processing your request..."):
                    try:
                        payload = {"query": query}
                        response = requests.post(f"{API_BASE_URL}{endpoint}", json=payload, timeout=120)
                        
                        if response.status_code == 200:
                            st.success("Answer from AI Analyst:")
                            response_data = response.json()
                            
                            # Display text answer
                            st.markdown(f"> {response_data.get('answer')}")
           # <<< START OF THE FIX: Check for and display the plot >>>
                            if response_data.get("plot_url"):
                                st.image(response_data["plot_url"], caption="Generated Plot")
                            # <<< END OF THE FIX >>>
                            # If the response contains table data, display it
                            if response_data.get("data"):
                                df_response = pd.DataFrame(response_data["data"])
                                st.dataframe(df_response, use_container_width=True)

                        else:
                            st.error(f"The AI Analyst encountered an error: {response.text}")
                    except Exception as e:
                        st.error(f"Connection Error: Could not reach the AI Analyst. Details: {e}")
                        


    with tab2:
        st.subheader("Deep Dive into the Talent Pool")
        candidate_insights = data.get("candidate_insights", {})
        
        chart_cols1 = st.columns(2)
        with chart_cols1[0]:
            fig_types = create_pie_chart(candidate_insights.get("types"), "Candidate Type Distribution")
            if fig_types:
                st.plotly_chart(fig_types, use_container_width=True)
            else:
                st.info("No candidate data to show type distribution.")

        with chart_cols1[1]:
            top_locations = candidate_insights.get("top_locations", {})
            if top_locations:
                df_loc = pd.DataFrame(list(top_locations.items()), columns=['Location', 'Count']).sort_values('Count')
                fig_loc = px.bar(df_loc, x='Count', y='Location', orientation='h', title='Top 10 Candidate Locations')
                st.plotly_chart(fig_loc, use_container_width=True)
            else:
                st.info("No location data available for candidates.")

        top_skills = candidate_insights.get("top_skills", {})
        if top_skills:
            st.subheader("Most Common Skills in Talent Pool")
            df_skills = pd.DataFrame(list(top_skills.items()), columns=['Skill', 'Count']).sort_values('Count')
            fig_skills = px.bar(df_skills, x='Count', y='Skill', orientation='h', title='Top 15 Candidate Technical Skills')
            st.plotly_chart(fig_skills, use_container_width=True)
        else:
            st.info("No technical skills data available to analyze.")

    with tab3:
        st.subheader("Overview of Job Descriptions")
        jd_insights = data.get("jd_insights", {})
        
        fig_jd_status = create_pie_chart(jd_insights.get("status_counts"), "Job Description Status")
        if fig_jd_status:
            st.plotly_chart(fig_jd_status, use_container_width=True)
        else:
            st.info("No Job Description data available.")
            
    with tab4:
                #as
        st.subheader("Key Performance Indicators")
        kpis = data.get("kpis", {})
        kpi_cols = st.columns(4)
        kpi_cols[0].metric("Total Candidates", kpis.get("total_candidates", 0))
        kpi_cols[1].metric("Active Jobs", kpis.get("total_jobs", 0))
        kpi_cols[2].metric("Total Hires", kpis.get("total_hired", 0))
        kpi_cols[3].metric("Overall Hire Rate", f"{kpis.get('hire_rate', 0)}%")
        
        st.subheader("Recruitment Funnel")
        funnel_data = data.get("hiring_funnel", {})
        if funnel_data and sum(funnel_data.get('values', [])) > 0:
            fig_funnel = px.funnel(x=funnel_data['values'], y=funnel_data['stages'])
            fig_funnel.update_layout(margin=dict(l=50, r=50, t=50, b=50))
            st.plotly_chart(fig_funnel, use_container_width=True)
        else:
            st.info("No hiring data available to build the funnel.")

                        
                        


