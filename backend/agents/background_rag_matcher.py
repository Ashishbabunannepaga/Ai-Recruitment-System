



# agents/background_rag_matcher.py

import logging
import json
import time
from .llm_config import llm
from .schemas import RagScoreData
from utils.db import get_db_connection
from langchain.output_parsers import PydanticOutputParser
from .prompt_loader import get_prompt # <-- ADD THIS IMPORT

logger = logging.getLogger(__name__)

class BackgroundRagMatcher:
    def __init__(self, db_connection):
        self.conn = db_connection

    def _get_resume_chunks(self, resume_id):
        with self.conn.cursor() as cur:
            cur.execute("SELECT content FROM resume_chunks WHERE resume_id = %s", (resume_id,))
            return "\n".join([row[0] for row in cur.fetchall()])

    def _fetch_all_jds(self):
        with self.conn.cursor() as cur:
            cur.execute("SELECT jd_id, required_skills, experience_level FROM jobdescriptions WHERE status = 'Processed'")
            return cur.fetchall()

    def run(self, resume_id: int):
        resume_context = self._get_resume_chunks(resume_id)
        if not resume_context:
            print(f"RAG-MATCH: No text chunks found for resume {resume_id}, skipping.")
            return

        all_jds = self._fetch_all_jds()
        match_results = []
        
        parser = PydanticOutputParser(pydantic_object=RagScoreData)
        
        # <<< START OF CHANGE: Load prompt from YAML >>>
        prompt = get_prompt("background_rag_scorer").partial(
            format_instructions=parser.get_format_instructions()
        )
        # <<< END OF CHANGE >>>
        
        chain = prompt | llm

        for jd_id, required_skills, jd_experience in all_jds:
            try:
                logger.debug(f"RAG-MATCH: Scoring resume {resume_id} against JD {jd_id}...")
                ai_message = chain.invoke({
                    "context": resume_context,
                    "required_skills": ", ".join(required_skills or []),
                    "jd_experience": jd_experience or "Not specified"
                })
                parsed_output = parser.parse(ai_message.content)
                match_results.append((resume_id, jd_id, parsed_output.match_score))

            except Exception as e:
                if "ResourceExhausted" in str(e) or "429" in str(e):
                    logger.debug(f"RAG-MATCH-WARNING: Rate limit hit for resume {resume_id} vs JD {jd_id}. Scoring as 0 and continuing.")
                else:
                    logger.debug(f"RAG-MATCH-ERROR: Could not score resume {resume_id} against JD {jd_id}. Error: {e}")
                
                match_results.append((resume_id, jd_id, 0.0))
            
            print("RAG-MATCH-DEBUG: Waiting for 2 seconds before next request...")
            time.sleep(2)

        if match_results:
            with self.conn.cursor() as cur:
                for res_id, jd_id, score in match_results:
                    cur.execute("""
                        INSERT INTO master_matches (resume_id, jd_id, match_score) VALUES (%s, %s, %s)
                        ON CONFLICT (resume_id, jd_id) DO UPDATE SET match_score = EXCLUDED.match_score
                    """, (res_id, jd_id, score))
            self.conn.commit()
            logger.debug(f"RAG-MATCH: Saved {len(match_results)} AI-powered scores for resume {resume_id}.")
            
            
            
            



