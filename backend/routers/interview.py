

# backend/routers/interview.py

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import List, Optional
from datetime import date
from utils.db import get_db_connection
import logging

logger = logging.getLogger(__name__)

router = APIRouter()

class InterviewSchedule(BaseModel):
    jd_id: int; resume_id: int; candidate_name: str; interview_date: date

class InterviewUpdate(BaseModel):
    jd_id: int; resume_id: int; oa_status: str; manager_status: str; hr_status: str; overall_status: Optional[str] = None

@router.post("/schedule-interviews")
def schedule_interviews(candidates: List[InterviewSchedule]):
    with get_db_connection() as conn, conn.cursor() as cur:
        for cand in candidates:
            cur.execute("""
                INSERT INTO interview_schedule (jd_id, resume_id, candidate_name, interview_date) VALUES (%s, %s, %s, %s)
                ON CONFLICT (jd_id, resume_id) DO UPDATE SET
                    candidate_name = EXCLUDED.candidate_name, interview_date = EXCLUDED.interview_date,
                    overall_status = 'Scheduled', oa_status = 'Pending', manager_status = 'Pending', hr_status = 'Pending'
            """, (cand.jd_id, cand.resume_id, cand.candidate_name, cand.interview_date))
        conn.commit()
    return {"message": f"{len(candidates)} interviews scheduled."}

@router.get("/scheduled-interviews")
def get_scheduled_interviews(jd_id: int):
    with get_db_connection() as conn, conn.cursor() as cur:
        cur.execute("SELECT resume_id, candidate_name, oa_status, manager_status, hr_status, interview_date FROM interview_schedule WHERE jd_id = %s", (jd_id,))
        rows = cur.fetchall()
        return [{"resume_id": r[0], "candidate_name": r[1], "oa_status": r[2], "manager_status": r[3], "hr_status": r[4], "interview_date": r[5]} for r in rows]

@router.get("/all-schedules")
def get_all_schedules():
    with get_db_connection() as conn, conn.cursor() as cur:
        cur.execute("""
            SELECT i.candidate_name, j.job_name, i.overall_status, i.interview_date, 
                   i.oa_status, i.manager_status, i.hr_status, r.uploaded_by_user
            FROM interview_schedule i 
            JOIN jobdescriptions j ON i.jd_id = j.jd_id
            JOIN resumes r ON i.resume_id = r.resume_id
            WHERE i.overall_status NOT IN ('Hired', 'Rejected') ORDER BY i.interview_date ASC
        """)
        return [{"candidate": r[0], "job_title": r[1], "status": r[2], "date": r[3], "oa": r[4], "manager": r[5], "hr": r[6], "uploaded_by_user": r[7]} for r in cur.fetchall()]

@router.post("/update-interview-status")
def update_status(update: InterviewUpdate):
    with get_db_connection() as conn, conn.cursor() as cur:
        cur.execute("UPDATE interview_schedule SET oa_status = %s, manager_status = %s, hr_status = %s, overall_status = %s WHERE jd_id = %s AND resume_id = %s",
                    (update.oa_status, update.manager_status, update.hr_status, update.overall_status, update.jd_id, update.resume_id))
        if cur.rowcount == 0: raise HTTPException(status_code=404, detail="Candidate not found.")
        conn.commit()
    return {"message": "Interview status updated."}

@router.get("/final-list/selected")
def get_final_selected():
    """Fetches candidates whose overall status is 'Hired'."""
    with get_db_connection() as conn, conn.cursor() as cur:
        cur.execute("""
            SELECT r.name, jd.job_name, i.overall_status, r.uploaded_by_user
            FROM interview_schedule i
            JOIN resumes r ON i.resume_id = r.resume_id
            JOIN jobdescriptions jd ON i.jd_id = jd.jd_id
            WHERE i.overall_status = 'Hired'
        """)
        return [{"name": row[0], "job": row[1], "status": row[2], "uploaded_by_user": row[3]} for row in cur.fetchall()]

@router.get("/final-list/not-selected")
def get_final_not_selected():
    """Fetches candidates whose overall status is 'Rejected'."""
    with get_db_connection() as conn, conn.cursor() as cur:
        cur.execute("""
            SELECT r.name, jd.job_name, i.overall_status AS elimination_round, r.uploaded_by_user
            FROM interview_schedule i
            JOIN resumes r ON i.resume_id = r.resume_id
            JOIN jobdescriptions jd ON i.jd_id = jd.jd_id
            WHERE i.overall_status = 'Rejected'
        """)
        return [{"name": row[0], "job": row[1], "elimination_round": row[2], "uploaded_by_user": row[3]} for row in cur.fetchall()]
        
        
        
        


