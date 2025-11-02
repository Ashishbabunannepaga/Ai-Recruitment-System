
# worker.py

import time
import json
from agents.resume_agent import ResumeAgent
from agents.jd_agent import JDAgent
from utils.db import get_db_connection
from agents.rag_services import extract_text_from_file, chunk_documents
from agents.proactive_matching_agent import ProactiveMatchingAgent
import logging

# --- LOGGING CONFIGURATION ---
logging.basicConfig(level=logging.INFO,
                    format='%(asctime)s - %(levelname)s - %(name)s - %(message)s',
                    handlers=[
                        logging.FileHandler("app.log"),
                        logging.StreamHandler()
                    ])

logger = logging.getLogger(__name__)



def process_pending_resumes():
    """Processes pending resumes, extracts data, chunks for RAG, and runs proactive matching."""
    conn = get_db_connection()
    if not conn: return
    pending_resume = None
    try:
        with conn, conn.cursor() as cur:
            cur.execute("SELECT resume_id, raw_resume_path, source FROM resumes WHERE status = 'Pending Analysis' ORDER BY upload_date LIMIT 1 FOR UPDATE SKIP LOCKED")
            pending_resume = cur.fetchone()
            if pending_resume:
                cur.execute("UPDATE resumes SET status = 'Processing' WHERE resume_id = %s", (pending_resume[0],))
    finally:
        if conn: conn.close()

    if not pending_resume: return

    resume_id, filepath, source = pending_resume
    try:
        agent = ResumeAgent(filepath, source)
        agent.run(resume_id)

        docs = extract_text_from_file(filepath)
        chunks = chunk_documents(docs)
        with get_db_connection() as update_conn, update_conn.cursor() as cur:
            cur.execute("DELETE FROM resume_chunks WHERE resume_id = %s", (resume_id,))
            for chunk in chunks:
                cur.execute("INSERT INTO resume_chunks (resume_id, content) VALUES (%s, %s)", (resume_id, chunk.page_content))

        logger.info(f"WORKER-INFO: Starting proactive matching for new resume {resume_id}...")
        with get_db_connection() as match_conn:
            proactive_agent = ProactiveMatchingAgent(match_conn)
            proactive_agent.run(resume_id)
        logger.info(f"WORKER-INFO: Proactive matching complete for resume {resume_id}.")

        with get_db_connection() as update_conn, update_conn.cursor() as cur:
            cur.execute("UPDATE resumes SET status = 'Processed' WHERE resume_id = %s", (resume_id,))
        logger.info(f"SUCCESS: Fully processed resume_id: {resume_id}")

    except Exception as e:
        logger.error(f"A fatal error occurred during RESUME processing for ID {resume_id}: {e}")
        with get_db_connection() as update_conn, update_conn.cursor() as cur:
            cur.execute("UPDATE resumes SET status = 'Failed Analysis' WHERE resume_id = %s", (resume_id,))

def process_pending_jds():
    conn = get_db_connection();
    if not conn: return
    pending_jd = None
    try:
        with conn, conn.cursor() as cur:
            cur.execute("SELECT jd_id, raw_jd_path FROM jobdescriptions WHERE status = 'Pending Analysis' ORDER BY upload_date LIMIT 1 FOR UPDATE SKIP LOCKED")
            pending_jd = cur.fetchone()
            if pending_jd: cur.execute("UPDATE jobdescriptions SET status = 'Processing' WHERE jd_id = %s", (pending_jd[0],))
    finally:
        if conn: conn.close()
    if not pending_jd: return

    jd_id, filepath = pending_jd
    try:
        agent = JDAgent(filepath)
        llm_output = agent.run()
        if llm_output:
            with get_db_connection() as update_conn, update_conn.cursor() as cur:
                # FIX: Be defensive when getting potentially missing keys before processing them.
                responsibilities = llm_output.get('responsibilities', None)
                if isinstance(responsibilities, list):
                    responsibilities = "\n".join(f"- {item}" for item in responsibilities)
                
                education = llm_output.get('education_requirements', None)
                if isinstance(education, list):
                    education = "\n".join(f"- {item}" for item in education)
                
                cur.execute("""
                    UPDATE jobdescriptions SET 
                        job_name = %s, required_skills = %s, experience_level = %s, 
                        education_requirements = %s, responsibilities = %s, grade_level = %s,
                        designation = %s, role = %s, preferences = %s, jd_classification = %s,
                        status = 'Processed' 
                    WHERE jd_id = %s
                """, (
                    llm_output.get('job_name'), json.dumps(llm_output.get('required_skills', [])), llm_output.get('experience_level', 'Not Specified'),
                    education, responsibilities, llm_output.get('grade_level'),
                    llm_output.get('designation'), llm_output.get('role'), json.dumps(llm_output.get('preferences', {})), llm_output.get('jd_classification'),
                    jd_id
                ))

            docs = extract_text_from_file(filepath); chunks = chunk_documents(docs)
            with get_db_connection() as update_conn, update_conn.cursor() as cur:
                cur.execute("DELETE FROM jd_chunks WHERE jd_id = %s", (jd_id,))
                for chunk in chunks: cur.execute("INSERT INTO jd_chunks (jd_id, content) VALUES (%s, %s)", (jd_id, chunk.page_content))
            logger.debug(f"Successfully processed JD ID: {jd_id}")
        else:
            raise Exception("AI model failed to extract data from the JD.")
    except Exception as e:
        logger.error(f"Error during JD agent processing for ID {jd_id}: {e}")
        with get_db_connection() as update_conn, update_conn.cursor() as cur: cur.execute("UPDATE jobdescriptions SET status = 'Failed Analysis' WHERE jd_id = %s", (jd_id,))


if __name__ == "__main__":
    print("--- Starting Background Worker ---")
    while True:
        process_pending_resumes()
        process_pending_jds()
        print("--- Worker cycle complete. Waiting 10 seconds. ---")
        time.sleep(10)
        
        
        
        


