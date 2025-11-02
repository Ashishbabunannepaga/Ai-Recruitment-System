import os
import json
from typing import List, Optional, Dict
from datetime import date
import tempfile
import logging

# Import FastAPI and StaticFiles for serving plots
from fastapi import FastAPI, File, UploadFile, Form, HTTPException, Query
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from werkzeug.utils import secure_filename

# Import application-specific modules
from routers import interview, analytics
from config import UPLOAD_FOLDER_RESUMES, UPLOAD_FOLDER_JDS
from utils.db import get_db_connection
from agents.rag_chain import process_rag_query
from agents.resume_agent import ResumeAgent
from agents.jd_agent import JDAgent

# --- LOGGING CONFIGURATION ---
logging.basicConfig(level=logging.INFO,
                    format='%(asctime)s - %(levelname)s - %(name)s - %(message)s',
                    handlers=[
                        logging.FileHandler("app.log"),
                        logging.StreamHandler()
                    ])
logger = logging.getLogger(__name__)

# --- APP INITIALIZATION ---
app = FastAPI(title="AI Resume Analyzer API (RAG-Powered)")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_credentials=True, allow_methods=["*"], allow_headers=["*"])

# --- STATIC FILE SERVING FOR PLOTS ---
# Create the directory structure if it doesn't exist
os.makedirs("static/plots", exist_ok=True)
# Mount the 'static' directory to be accessible at the '/static' URL path
app.mount("/static", StaticFiles(directory="static"), name="static")

# --- PYDANTIC MODELS ---
class Candidate(BaseModel):
    resume_id: int
    employee_id: Optional[str] = None
    name: str
    email: Optional[str] = None
    phone: Optional[str] = None
    experience_summary: Optional[str] = None
    upload_date: str
    status: str
    uploaded_by_user: Optional[str] = None
    relocation_status: Optional[str] = None
    expiry_date: Optional[date] = None
    experience_years: Optional[str] = None
    key_accomplishments: Optional[List[str]] = None
    location: Optional[str] = None
    companies: Optional[List[str]] = None
    education: Optional[List[str]] = None
    technical_skills: Optional[list] = None
    business_skills: Optional[list] = None
    industry_skills: Optional[list] = None
    experience_types: Optional[list] = None
    roles: Optional[list] = None
    niche_skills: Optional[list] = None
    traction_skills: Optional[list] = None
    skill_proficiency: Optional[Dict[str, str]] = None
    skill_experience: Optional[Dict[str, str]] = None
    grade_level: Optional[str] = None
    designation: Optional[str] = None
    role: Optional[str] = None
    preferences: Optional[Dict[str, str]] = None
    candidate_type: Optional[str] = None

class JobDescription(BaseModel):
    jd_id: int
    job_name: str
    required_skills: Optional[list] = None
    upload_date: str
    account_team: Optional[str] = None
    project_name: Optional[str] = None
    status: str
    uploaded_by_user: Optional[str] = None
    experience_level: Optional[str] = None
    grade_level: Optional[str] = None
    designation: Optional[str] = None
    role: Optional[str] = None
    preferences: Optional[Dict[str, str]] = None
    jd_classification: Optional[str] = None

class RAGQueryRequest(BaseModel):
    query: Optional[str] = None
    jd_id: Optional[int] = None

# --- FILTER DATA ENDPOINTS ---
@app.get("/explorer/filters")
def get_explorer_filter_options():
    conn = get_db_connection()
    filters = { "locations": [], "skills": [], "designations": [], "account_teams": [], "project_names": [] }
    if not conn: return filters
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT DISTINCT location FROM resumes WHERE location IS NOT NULL AND location != '' ORDER BY location")
            filters["locations"] = [row[0] for row in cur.fetchall()]
            cur.execute("SELECT DISTINCT elem FROM skills, jsonb_array_elements_text(technical_skills) AS elem ORDER BY elem")
            filters["skills"] = [row[0] for row in cur.fetchall()]
            cur.execute("SELECT DISTINCT designation FROM jobdescriptions WHERE designation IS NOT NULL AND designation != '' ORDER BY designation")
            filters["designations"] = [row[0] for row in cur.fetchall()]
            cur.execute("SELECT DISTINCT account_team FROM jobdescriptions WHERE account_team IS NOT NULL AND account_team != '' ORDER BY account_team")
            filters["account_teams"] = [row[0] for row in cur.fetchall()]
            cur.execute("SELECT DISTINCT project_name FROM jobdescriptions WHERE project_name IS NOT NULL AND project_name != '' ORDER BY project_name")
            filters["project_names"] = [row[0] for row in cur.fetchall()]
    finally:
        if conn: conn.close()
    return filters

@app.get("/jds/filters")
def get_jd_filter_options():
    conn = get_db_connection()
    filters = { "grade_levels": [], "designations": [], "roles": [], "skills": [], "account_teams": [], "project_names": [] }
    if not conn: return filters
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT DISTINCT grade_level FROM jobdescriptions WHERE grade_level IS NOT NULL AND grade_level != '' ORDER BY grade_level")
            filters["grade_levels"] = [row[0] for row in cur.fetchall()]
            cur.execute("SELECT DISTINCT designation FROM jobdescriptions WHERE designation IS NOT NULL AND designation != '' ORDER BY designation")
            filters["designations"] = [row[0] for row in cur.fetchall()]
            cur.execute("SELECT DISTINCT role FROM jobdescriptions WHERE role IS NOT NULL AND role != '' ORDER BY role")
            filters["roles"] = [row[0] for row in cur.fetchall()]
            cur.execute("SELECT DISTINCT elem FROM jobdescriptions, jsonb_array_elements_text(required_skills) AS elem ORDER BY elem")
            filters["skills"] = [row[0] for row in cur.fetchall()]
            cur.execute("SELECT DISTINCT account_team FROM jobdescriptions WHERE account_team IS NOT NULL AND account_team != '' ORDER BY account_team")
            filters["account_teams"] = [row[0] for row in cur.fetchall()]
            cur.execute("SELECT DISTINCT project_name FROM jobdescriptions WHERE project_name IS NOT NULL AND project_name != '' ORDER BY project_name")
            filters["project_names"] = [row[0] for row in cur.fetchall()]
    finally:
        if conn: conn.close()
    return filters

# --- EXPLORER AND PREVIEW ENDPOINTS ---
@app.get("/explorer/matches")
def get_explorer_matches(
    locations: Optional[List[str]] = Query(None),
    skills: Optional[List[str]] = Query(None),
    designations: Optional[List[str]] = Query(None),
    min_score: Optional[float] = None,
    experience_years: Optional[str] = None,
    candidate_type: Optional[str] = None,
    uploaded_by_user: Optional[str] = None,
    candidate_name: Optional[str] = None,
    job_name: Optional[str] = None,
    account_team: Optional[str] = Query(None),
    project_name: Optional[str] = Query(None)
):
    conn = get_db_connection()
    try:
        with conn.cursor() as cur:
            base_query = """
                SELECT
                    r.name, r.experience_years, r.location, r.status, jd.job_name,
                    jd.account_team, COALESCE(mm.match_score, 0), r.uploaded_by_user,
                    r.resume_id, jd.jd_id, r.employee_id, r.candidate_type, jd.project_name
                FROM
                    resumes r
                CROSS JOIN
                    jobdescriptions jd
                LEFT JOIN
                    master_matches mm ON r.resume_id = mm.resume_id AND jd.jd_id = mm.jd_id
                LEFT JOIN
                    skills s ON r.resume_id = s.resume_id
                WHERE
                    r.status = 'Processed' AND jd.status = 'Processed'
            """
            conditions, params = [], []

            if locations: conditions.append("r.location IN %s"); params.append(tuple(locations))
            if skills: conditions.append("s.technical_skills ?| array[%s]"); params.append(skills)
            if designations: conditions.append("jd.designation IN %s"); params.append(tuple(designations))
            if min_score is not None and min_score > 0: conditions.append("mm.match_score >= %s"); params.append(min_score)
            if candidate_type and candidate_type != "All": conditions.append("r.candidate_type = %s"); params.append(candidate_type)
            if uploaded_by_user and uploaded_by_user != "All": conditions.append("r.uploaded_by_user = %s"); params.append(uploaded_by_user)
            if candidate_name: conditions.append("r.name ILIKE %s"); params.append(f"%{candidate_name}%")
            if job_name: conditions.append("jd.job_name ILIKE %s"); params.append(f"%{job_name}%")
            if account_team and account_team != "All": conditions.append("jd.account_team = %s"); params.append(account_team)
            if project_name and project_name != "All": conditions.append("jd.project_name = %s"); params.append(project_name)

            if experience_years:
                try:
                    num_years = int(''.join(filter(str.isdigit, experience_years)))
                    conditions.append("CAST(regexp_replace(r.experience_years, '[^0-9]', '', 'g') AS INTEGER) >= %s")
                    params.append(num_years)
                except (ValueError, TypeError): pass

            if conditions:
                base_query += " AND " + " AND ".join(conditions)

            base_query += " ORDER BY match_score DESC, r.name, jd.job_name"

            cur.execute(base_query, tuple(params))

            results = [{
                "candidate_name": r[0], "experience": r[1], "location": r[2], "status": r[3],
                "matched_job": r[4], "account_team": r[5], "score": float(r[6]),
                "uploaded_by_user": r[7], "resume_id": r[8], "jd_id": r[9], "employee_id": r[10],
                "candidate_type": r[11], "project_name": r[12]
            } for r in cur.fetchall()]
            return results
    finally:
        if conn: conn.close()

@app.post("/preview/resume")
async def preview_resume(file: UploadFile = File(...)):
    tmp_path = None
    try:
        with tempfile.NamedTemporaryFile(delete=False, suffix=os.path.splitext(file.filename)[1]) as tmp:
            tmp.write(await file.read())
            tmp_path = tmp.name
        agent = ResumeAgent(file_path=tmp_path, source="PREVIEW")
        extracted_data = agent.preview_extract()
        if not extracted_data: raise HTTPException(status_code=500, detail="AI Agent failed to extract data.")
        return extracted_data
    except Exception as e:
        logger.error("Preview resume failed for file %s", file.filename, exc_info=True)
        raise HTTPException(status_code=500, detail=f"Failed to process file: {str(e)}")
    finally:
        if tmp_path and os.path.exists(tmp_path): os.unlink(tmp_path)

@app.post("/preview/jd")
async def preview_jd(file: UploadFile = File(...)):
    tmp_path = None
    try:
        with tempfile.NamedTemporaryFile(delete=False, suffix=os.path.splitext(file.filename)[1]) as tmp:
            tmp.write(await file.read())
            tmp_path = tmp.name
        agent = JDAgent(file_path=tmp_path)
        extracted_data = agent.preview_extract()
        if not extracted_data: raise HTTPException(status_code=500, detail="AI Agent failed to extract data.")
        return extracted_data
    except Exception as e:
        logger.error("Preview JD failed for file %s", file.filename, exc_info=True)
        raise HTTPException(status_code=500, detail=f"Failed to process file: {str(e)}")
    finally:
        if tmp_path and os.path.exists(tmp_path): os.unlink(tmp_path)

# --- UPLOAD ENDPOINTS ---
@app.post("/upload_resume")
async def upload_resume(files: List[UploadFile] = File(...), source: str = Form(...), uploaded_by_user: str = Form(...)):
    conn = get_db_connection()
    try:
        with conn, conn.cursor() as cur:
            for file in files:
                filename = secure_filename(file.filename)
                filepath = os.path.join(UPLOAD_FOLDER_RESUMES, filename)
                with open(filepath, "wb") as buffer: buffer.write(await file.read())
                cur.execute("INSERT INTO resumes (name, source, raw_resume_path, status, uploaded_by_user) VALUES (%s, %s, %s, %s, %s)",
                            (os.path.splitext(filename)[0], source, filepath, 'Pending Analysis', uploaded_by_user))
        logger.info("%d resume files have been uploaded by %s and queued for analysis.", len(files), uploaded_by_user)
    finally:
        if conn: conn.close()
    return {"success": True, "message": f"{len(files)} resumes queued successfully."}

@app.post("/upload_jd")
async def upload_jd(files: List[UploadFile] = File(...), account_team: str = Form(...), project_name: str = Form(...), uploaded_by_user: str = Form(...)):
    conn = get_db_connection()
    try:
        with conn, conn.cursor() as cur:
            for file in files:
                filename = secure_filename(file.filename)
                filepath = os.path.join(UPLOAD_FOLDER_JDS, filename)
                with open(filepath, "wb") as buffer: buffer.write(await file.read())
                cur.execute("INSERT INTO jobdescriptions (job_name, account_team, project_name, raw_jd_path, status, uploaded_by_user) VALUES (%s, %s, %s, %s, %s, %s)",
                            (os.path.splitext(filename)[0], account_team, project_name, filepath, 'Pending Analysis', uploaded_by_user))
        logger.info("%d JD files have been uploaded by %s for team %s and queued for analysis.", len(files), uploaded_by_user, account_team)
    finally:
        if conn: conn.close()
    return {"success": True, "message": f"{len(files)} JDs queued successfully."}

# --- DATA FETCHING ENDPOINTS ---
@app.get("/candidates", response_model=List[Candidate])
def get_candidates(
    skills: Optional[List[str]] = Query(None),
    designations: Optional[List[str]] = Query(None),
    locations: Optional[List[str]] = Query(None),
    experience_years: Optional[str] = None,
    candidate_type: Optional[str] = None,
    uploaded_by_user: Optional[str] = None,
    name: Optional[str] = None,
    status: Optional[str] = None
):
    conn = get_db_connection()
    try:
        with conn.cursor() as cur:
            base_query = """
                SELECT
                    r.resume_id, r.employee_id, r.name, r.email, r.phone, r.experience_summary,
                    r.upload_date, r.status, r.uploaded_by_user, r.expiry_date, r.relocation_status,
                    r.experience_years, r.key_accomplishments, r.location, r.companies, r.education,
                    s.technical_skills, s.business_skills, s.industry_skills, s.experience_types,
                    s.roles, s.niche_skills, s.traction_skills, s.skill_proficiency, s.skill_experience,
                    r.grade_level, r.designation, r.role, r.preferences, r.candidate_type
                FROM resumes r LEFT JOIN skills s ON r.resume_id = s.resume_id
            """
            conditions, params = [], []

            if skills: conditions.append("s.technical_skills ?| array[%s]"); params.append(skills)
            if designations: conditions.append("r.designation IN %s"); params.append(tuple(designations))
            if locations: conditions.append("r.location IN %s"); params.append(tuple(locations))
            if candidate_type and candidate_type != "All": conditions.append("r.candidate_type = %s"); params.append(candidate_type)
            if uploaded_by_user and uploaded_by_user != "All": conditions.append("r.uploaded_by_user = %s"); params.append(uploaded_by_user)
            if name: conditions.append("r.name ILIKE %s"); params.append(f"%{name}%")
            if status and status != "Any": conditions.append("r.status = %s"); params.append(status)

            if experience_years:
                try:
                    num_years = int(''.join(filter(str.isdigit, experience_years)))
                    conditions.append("CAST(regexp_replace(r.experience_years, '[^0-9]', '', 'g') AS INTEGER) >= %s")
                    params.append(num_years)
                except (ValueError, TypeError): pass

            if conditions: base_query += " WHERE " + " AND ".join(conditions)
            base_query += " ORDER BY r.upload_date DESC"

            cur.execute(base_query, tuple(params))

            return [{
                "resume_id": r[0], "employee_id": r[1], "name": r[2], "email": r[3], "phone": r[4],
                "experience_summary": r[5], "upload_date": r[6].strftime('%d-%b-%Y %H:%M') if r[6] else 'N/A',
                "status": r[7], "uploaded_by_user": r[8], "expiry_date": r[9], "relocation_status": r[10],
                "experience_years": r[11], "key_accomplishments": json.loads(r[12]) if isinstance(r[12], str) else (r[12] or []),
                "location": r[13], "companies": json.loads(r[14]) if isinstance(r[14], str) else (r[14] or []),
                "education": json.loads(r[15]) if isinstance(r[15], str) else (r[15] or []),
                "technical_skills": r[16], "business_skills": r[17], "industry_skills": r[18],
                "experience_types": r[19], "roles": r[20], "niche_skills": r[21], "traction_skills": r[22],
                "skill_proficiency": r[23], "skill_experience": r[24],
                "grade_level": r[25], "designation": r[26], "role": r[27], "preferences": r[28],
                "candidate_type": r[29]
            } for r in cur.fetchall()]
    finally:
        if conn: conn.close()

@app.get("/jds", response_model=List[JobDescription])
def get_jds(
    job_name: Optional[str] = None,
    skills: Optional[List[str]] = Query(None),
    designations: Optional[List[str]] = Query(None),
    experience_level: Optional[str] = None,
    uploaded_by_user: Optional[str] = None,
    account_team: Optional[str] = Query(None),
    project_name: Optional[str] = Query(None)
):
    conn = get_db_connection()
    try:
        with conn.cursor() as cur:
            base_query = """
                SELECT
                    jd_id, job_name, required_skills, experience_level, upload_date,
                    account_team, project_name, status, uploaded_by_user,
                    grade_level, designation, role, preferences, jd_classification
                FROM jobdescriptions
            """
            conditions, params = [], []

            if job_name: conditions.append("job_name ILIKE %s"); params.append(f"%{job_name}%")
            if skills: conditions.append("required_skills ?| array[%s]"); params.append(skills)
            if designations: conditions.append("designation IN %s"); params.append(tuple(designations))
            if uploaded_by_user and uploaded_by_user != "All": conditions.append("uploaded_by_user = %s"); params.append(uploaded_by_user)
            if account_team and account_team != "All": conditions.append("account_team = %s"); params.append(account_team)
            if project_name and project_name != "All": conditions.append("project_name = %s"); params.append(project_name)

            if experience_level:
                try:
                    num_years = int(''.join(filter(str.isdigit, experience_level)))
                    conditions.append("CAST(regexp_replace(experience_level, '[^0-9]', '', 'g') AS INTEGER) >= %s")
                    params.append(num_years)
                except (ValueError, TypeError): pass

            if conditions: base_query += " WHERE " + " AND ".join(conditions)
            base_query += " ORDER BY upload_date DESC"

            cur.execute(base_query, tuple(params))

            return [{
                "jd_id": r[0], "job_name": r[1], "required_skills": r[2], "experience_level": r[3],
                "upload_date": r[4].strftime('%d-%b-%Y %H:%M') if r[4] else 'N/A', "account_team": r[5], "project_name": r[6], "status": r[7],
                "uploaded_by_user": r[8], "grade_level": r[9], "designation": r[10], "role": r[11],
                "preferences": r[12], "jd_classification": r[13]
            } for r in cur.fetchall()]
    finally:
        if conn: conn.close()

@app.post("/rag_query")
def run_rag_query(request: RAGQueryRequest):
    if not request.query and not request.jd_id:
        raise HTTPException(status_code=400, detail="Query or jd_id required.")
    try:
        logger.info("Executing RAG query with jd_id: %s", request.jd_id)
        return process_rag_query(query=request.query, jd_id=request.jd_id)
    except Exception as e:
        logger.error("Error during RAG query execution for jd_id: %s", request.jd_id, exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))

# --- ROUTER INCLUSION ---
app.include_router(interview.router, prefix="/interview", tags=["Interview Management"])
app.include_router(analytics.router, prefix="/analytics", tags=["Analytics"])

# --- STARTUP EVENT ---
@app.on_event("startup")
def on_startup():
    logger.info("Application startup: Creating upload directories if they don't exist.")
    os.makedirs(UPLOAD_FOLDER_RESUMES, exist_ok=True)
    os.makedirs(UPLOAD_FOLDER_JDS, exist_ok=True)
    
    
