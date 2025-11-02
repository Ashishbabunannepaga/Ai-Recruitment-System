


from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
import pandas as pd
from langchain_community.agent_toolkits.sql.base import create_sql_agent
from langchain_community.agent_toolkits.sql.toolkit import SQLDatabaseToolkit
from langchain_community.utilities import SQLDatabase
from sqlalchemy import create_engine, text
import os
from urllib.parse import quote_plus
import logging
import uuid

from utils.db import get_db_connection
from agents.llm_config import llm 
from config import ANALYST_LLM_CONFIG 

from langchain_experimental.agents.agent_toolkits import create_pandas_dataframe_agent

logger = logging.getLogger(__name__)
router = APIRouter()

class QueryRequest(BaseModel):
    query: str

def get_db_engine():
    """Constructs a SQLAlchemy engine from environment variables, safely encoding the password."""
    db_user = os.getenv("DB_USER", "postgres")
    db_password_raw = os.getenv("DB_PASSWORD", "Vishwa@0404")
    db_password = quote_plus(db_password_raw)
    db_host = os.getenv("DB_HOST", "localhost")
    db_port = os.getenv("DB_PORT", "5432")
    db_name = os.getenv("DB_NAME", "resume_analyzer_db1")
    
    db_url = f"postgresql://{db_user}:{db_password}@{db_host}:{db_port}/{db_name}"
    return create_engine(db_url)

@router.get("/dashboard-summary")
def get_dashboard_summary():
    """
    Executes multiple optimized queries to gather all data needed for the 
    static analytics dashboard in a single API call.
    """
    try:
        with get_db_connection() as conn, conn.cursor() as cur:
            # 1. KPIs
            cur.execute("SELECT COUNT(*) FROM resumes WHERE status = 'Processed'")
            total_candidates = cur.fetchone()[0]
            cur.execute("SELECT COUNT(*) FROM jobdescriptions WHERE status = 'Processed'")
            total_jobs = cur.fetchone()[0]
            cur.execute("SELECT COUNT(*) FROM interview_schedule WHERE overall_status = 'Hired'")
            hired_count = cur.fetchone()[0]
            cur.execute("SELECT COUNT(*) FROM interview_schedule WHERE overall_status IN ('Hired', 'Rejected')")
            total_decisions = cur.fetchone()[0]
            hire_rate = (hired_count / total_decisions * 100) if total_decisions > 0 else 0

            # 2. Hiring Funnel
            cur.execute("""
                SELECT 
                    COALESCE(COUNT(*), 0) AS total_scheduled,
                    COALESCE(SUM(CASE WHEN oa_status = 'Passed' THEN 1 ELSE 0 END), 0) AS oa_passed,
                    COALESCE(SUM(CASE WHEN manager_status = 'Passed' THEN 1 ELSE 0 END), 0) AS manager_passed,
                    COALESCE(SUM(CASE WHEN hr_status = 'Passed' THEN 1 ELSE 0 END), 0) AS hr_passed,
                    COALESCE(SUM(CASE WHEN overall_status = 'Hired' THEN 1 ELSE 0 END), 0) AS hired
                FROM interview_schedule
            """)
            funnel_data = cur.fetchone()

            # 3. Candidate Type (Insider/Outsider)
            cur.execute("SELECT candidate_type, COUNT(*) FROM resumes WHERE status = 'Processed' GROUP BY candidate_type")
            candidate_types = {item[0]: item[1] for item in cur.fetchall()}

            # 4. Top 10 Candidate Locations
            cur.execute("SELECT location, COUNT(*) FROM resumes WHERE location IS NOT NULL GROUP BY location ORDER BY COUNT(*) DESC LIMIT 10")
            top_locations = {item[0]: item[1] for item in cur.fetchall()}

            # 5. Top 15 Technical Skills in the Talent Pool
            cur.execute("""
                SELECT skill, COUNT(*) FROM (
                    SELECT jsonb_array_elements_text(technical_skills) AS skill FROM skills
                ) AS unnested_skills
                GROUP BY skill ORDER BY COUNT(*) DESC LIMIT 15
            """)
            top_skills = {item[0]: item[1] for item in cur.fetchall()}
            
            # 6. Job Description Status
            cur.execute("SELECT status, COUNT(*) FROM jobdescriptions GROUP BY status")
            jd_status_counts = {item[0]: item[1] for item in cur.fetchall()}

        return {
            "kpis": {
                "total_candidates": total_candidates,
                "total_jobs": total_jobs,
                "total_hired": hired_count,
                "hire_rate": round(hire_rate, 2),
            },
            "hiring_funnel": {
                "stages": ["Scheduled", "OA Passed", "Manager Passed", "HR Passed", "Hired"],
                "values": list(funnel_data) if funnel_data else [0,0,0,0,0]
            },
            "candidate_insights": {
                "types": candidate_types,
                "top_locations": top_locations,
                "top_skills": top_skills,
            },
            "jd_insights": {
                "status_counts": jd_status_counts
            }
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error fetching dashboard summary data: {e}")


@router.post("/query")
def execute_agent_query(request: QueryRequest):
    try:
        engine = get_db_engine()
        db = SQLDatabase(engine, include_tables=['resumes', 'jobdescriptions', 'interview_schedule', 'skills', 'master_matches'])
        toolkit = SQLDatabaseToolkit(db=db, llm=llm)
        agent_executor = create_sql_agent(llm=llm, toolkit=toolkit, verbose=True, handle_parsing_errors=True)
        prompt = f"Based on the database schema, answer the following question: {request.query}"
        response = agent_executor.invoke(prompt)
        return {"answer": response.get("output", "I could not determine an answer from the database.")}
    except Exception as e:
        error_message = str(e)
        if "Could not parse LLM output" in error_message:
            error_message = "I was unable to form a conclusive answer from the data. Please try rephrasing your question."
        raise HTTPException(status_code=500, detail=f"Error processing your query: {error_message}")
        
@router.post("/dataframe-query")
def execute_dataframe_query(request: QueryRequest):
    try:
        engine = get_db_engine()
        if not engine:
            raise HTTPException(status_code=503, detail="Database connection could not be established.")

        query = """
            SELECT
                r.name AS candidate_name, r.experience_years, r.location, r.candidate_type,
                j.job_name, j.designation AS job_designation,
                COALESCE(m.match_score, 0) AS match_score, i.overall_status AS hiring_status
            FROM resumes r
            LEFT JOIN master_matches m ON r.resume_id = m.resume_id
            LEFT JOIN jobdescriptions j ON m.jd_id = j.jd_id
            LEFT JOIN interview_schedule i ON r.resume_id = i.resume_id AND m.jd_id = i.jd_id
            WHERE r.status = 'Processed' AND j.status = 'Processed'
        """
        
        with engine.connect() as connection:
            df = pd.read_sql_query(text(query), connection)
        
        df['hiring_status'].fillna('Not Scheduled', inplace=True)
        df['match_score'] = pd.to_numeric(df['match_score'], errors='coerce').fillna(0)

        if df.empty:
            return {"answer": "There is no processed data available to analyze."}

        # Generate a unique filename and path for the plot
        plot_filename = f"plot_{uuid.uuid4()}.png"
        plot_save_path = os.path.join("static", "plots", plot_filename)

        # Create an enhanced prompt that instructs the agent where to save the plot
        prompt_with_plot_instructions = f"""
        Thought: I need to answer the user's query. If the user asks for a plot, chart, or graph,
        I MUST generate it using Python's matplotlib or seaborn and save it to the following
        exact path: '{plot_save_path}'. After saving, I will confirm by saying 'I have
        saved the plot to {plot_save_path}'.

        User's query: {request.query}
        """

        pandas_agent = create_pandas_dataframe_agent(
            llm=llm,
            df=df,
            verbose=True,
            handle_parsing_errors=True,
            agent_executor_kwargs={"handle_parsing_errors": True},
            allow_dangerous_code=True
        )

        logger.info(f"Invoking LangChain Pandas agent with query: '{request.query}'")
        response = pandas_agent.invoke(prompt_with_plot_instructions)
        logger.info("LangChain Pandas agent invocation successful.")
        
        answer = response.get("output", "I was unable to determine an answer from the data.")
        
        plot_url = None
        if os.path.exists(plot_save_path):
            base_url = "http://127.0.0.1:5001" 
            plot_url = f"{base_url}/static/plots/{plot_filename}"
            logger.info(f"Plot confirmed to exist. URL: {plot_url}")
        else:
            logger.warning(f"Agent claimed to save plot, but it was not found at: {plot_save_path}")

        return {"answer": answer, "plot_url": plot_url}
    except HTTPException as http_exc:
        raise http_exc
    except Exception as e:
        logger.error(f"An unexpected error occurred in /dataframe-query setup: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"An unexpected error occurred: {e}")
        
        