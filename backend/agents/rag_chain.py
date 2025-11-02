# agents/rag_chain.py

import os
import json
from typing import List, Optional
import logging

from langchain_community.embeddings import OllamaEmbeddings
from langchain_core.exceptions import OutputParserException
from langchain.chains import RetrievalQA
from langchain_core.output_parsers import JsonOutputParser
from pydantic import BaseModel, Field

from .llm_config import llm
from utils.db import get_db_connection
from .prompt_loader import get_prompt # <-- ADD THIS IMPORT

try:
    from faiss import FAISS
except ImportError:
    from langchain_community.vectorstores import FAISS

logger = logging.getLogger(__name__)
# --- Configuration & Initialization ---
embedding_model = OllamaEmbeddings(model="nomic-embed-text")

class CandidateAnalysis(BaseModel):
    """Data model for the AI's analysis of a candidate against a JD."""
    match_score: int = Field(description="An estimated match score percentage (0-100) based on overall fit.")
    matching_skills: Optional[List[str]] = Field(description="A list of skills required by the job that are PRESENT in the resume.")
    unmatched_skills: Optional[List[str]] = Field(description="A list of skills required by the job that are MISSING from the resume.")
    experience: Optional[str] = Field(description="A summary of the candidate's years of experience from the resume.")
    summary: str = Field(description="A brief summary explaining the reasoning for the match score.")

json_parser = JsonOutputParser(pydantic_object=CandidateAnalysis)

# <<< START OF CHANGE: Load prompts from YAML >>>
jd_analysis_prompt_template = get_prompt("rag_jd_analyzer").partial(
    format_instructions=json_parser.get_format_instructions()
)

general_qa_prompt_template = get_prompt("rag_general_qa")
# <<< END OF CHANGE >>>


# --- Data Fetching & RAG Core Functions ---
def get_chunks_for_resume(resume_id: int):
    with get_db_connection() as conn, conn.cursor() as cur:
        cur.execute("SELECT content FROM resume_chunks WHERE resume_id = %s", (resume_id,))
        return "\n".join([row[0] for row in cur.fetchall()])

def fetch_all_text_chunks():
    all_chunks = []
    with get_db_connection() as conn, conn.cursor() as cur:
        cur.execute("SELECT content FROM resume_chunks"); all_chunks.extend([row[0] for row in cur.fetchall()])
        cur.execute("SELECT content FROM jd_chunks"); all_chunks.extend([row[0] for row in cur.fetchall()])
    return all_chunks

def perform_general_qa(query: str):
    all_texts = fetch_all_text_chunks()
    if not all_texts: return {"result": "Database is empty."}
    vectorstore = FAISS.from_texts(texts=all_texts, embedding=embedding_model)
    retriever = vectorstore.as_retriever()
    qa_chain = RetrievalQA.from_chain_type(llm=llm, retriever=retriever, chain_type_kwargs={"prompt": general_qa_prompt_template})
    response = qa_chain.invoke(query)
    return {"result": response.get('result', 'No answer found.')}

def perform_jd_specific_analysis(jd_id: int):
    jd_details = {}
    with get_db_connection() as conn, conn.cursor() as cur:
        cur.execute("SELECT job_name, required_skills, experience_level FROM jobdescriptions WHERE jd_id = %s", (jd_id,))
        jd_row = cur.fetchone()
        if not jd_row: return {"result": f"JD {jd_id} not found.", "matches": []}
        jd_details = {"job_title": jd_row[0], "required_skills": jd_row[1] or [], "experience": jd_row[2]}
        cur.execute("SELECT resume_id, name FROM resumes WHERE status = 'Processed'")
        all_resumes = cur.fetchall()
        if not all_resumes: return {"result": "No processed resumes found.", "matches": []}

    chain = jd_analysis_prompt_template | llm
    
    enhanced_matches = []
    for resume_id, candidate_name in all_resumes:
        context_text = get_chunks_for_resume(resume_id)
        if not context_text: continue

        try:
            logger.debug(f"RAG-DEBUG: Analyzing resume_id {resume_id} for JD {jd_id}...")
            ai_message_output = chain.invoke({
                "context": context_text,
                "required_skills": ", ".join(jd_details["required_skills"]),
                "jd_experience": jd_details["experience"]
            })
            raw_output_str = ai_message_output.content
            parsed_result = json_parser.parse(raw_output_str)
            
            parsed_result['resume_id'] = resume_id
            parsed_result['candidate_name'] = candidate_name
            enhanced_matches.append(parsed_result)
            logger.debug(f"RAG-DEBUG: Successfully parsed analysis for resume_id {resume_id}.")

        except OutputParserException as e:
            logger.error(f"AI PARSING ERROR for {candidate_name} (ID: {resume_id}): {e}")
            enhanced_matches.append({
                "resume_id": resume_id, "candidate_name": candidate_name, "match_score": 0,
                "matching_skills": ["ERROR"], "unmatched_skills": ["ERROR"], "experience": "AI Parsing Error",
                "summary": "Could not generate a report due to a malformed AI response."
            })
        except Exception as e:
            logger.error(f"GENERAL RAG ERROR for {candidate_name} (ID: {resume_id}): {e}")
            enhanced_matches.append({
                "resume_id": resume_id, "candidate_name": candidate_name, "match_score": 0,
                "matching_skills": ["ERROR"], "unmatched_skills": ["ERROR"], "experience": "General Error",
                "summary": "Could not generate a report due to a system error."
            })

    enhanced_matches.sort(key=lambda x: x.get("match_score", 0), reverse=True)
    for i, match in enumerate(enhanced_matches):
        match["rank"] = i + 1

    return { "result": f"Generated comparison for {len(enhanced_matches)} candidates against JD {jd_id}.", "matches": enhanced_matches }

def process_rag_query(query: str, jd_id: int = None):
    if jd_id: return perform_jd_specific_analysis(jd_id)
    return perform_general_qa(query)
    
    
    