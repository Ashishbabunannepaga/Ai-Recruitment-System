
# agents/proactive_matching_agent.py

import json
import logging
logger = logging.getLogger(__name__)

class ProactiveMatchingAgent:
    def __init__(self, db_connection):
        self.conn = db_connection

    def _fetch_resume_skills(self, resume_id):
        """Fetches the most important skills for a given resume."""
        with self.conn.cursor() as cur:
            cur.execute("SELECT technical_skills, traction_skills FROM skills WHERE resume_id = %s", (resume_id,))
            result = cur.fetchone()
            if not result: return set()
            resume_skills = set(result[0] or [])
            if result[1]:
                resume_skills.update(result[1])
            return resume_skills

    def _fetch_all_jds(self):
        """Fetches all currently processed and open job descriptions."""
        with self.conn.cursor() as cur:
            cur.execute("SELECT jd_id, required_skills FROM jobdescriptions WHERE status = 'Processed'")
            return cur.fetchall()

    def run(self, resume_id: int):
        """Calculates and saves match scores for a new resume against all open jobs."""
        resume_skills = self._fetch_resume_skills(resume_id)
        if not resume_skills:
            logger.error(f"PROACTIVE-MATCH: No skills found for resume {resume_id}, skipping.")
            return

        all_jds = self._fetch_all_jds()
        match_results = []

        for jd_id, required_skills in all_jds:
            if not required_skills: continue
            jd_skills = set(required_skills)
            matching_skills = resume_skills.intersection(jd_skills)
            score = round((len(matching_skills) / len(jd_skills)) * 100, 2) if jd_skills else 0.0
            match_results.append((resume_id, jd_id, score))

        if match_results:
            with self.conn.cursor() as cur:
                for res_id, jd_id, score in match_results:
                    cur.execute("""
                        INSERT INTO master_matches (resume_id, jd_id, match_score)
                        VALUES (%s, %s, %s)
                        ON CONFLICT (resume_id, jd_id) DO UPDATE SET match_score = EXCLUDED.match_score
                    """, (res_id, jd_id, score))
            self.conn.commit()
            logger.debug(f"PROACTIVE-MATCH: Saved {len(match_results)} matches for resume {resume_id}.")
            
            
            
            



