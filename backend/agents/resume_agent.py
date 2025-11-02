

# agents/resume_agent.py

import json
import time
from langchain.prompts import PromptTemplate
from langchain.output_parsers import PydanticOutputParser, OutputFixingParser
from langchain_core.exceptions import OutputParserException
from .llm_config import llm
from .schemas import ResumeData
from utils.db import get_db_connection
from .file_utils import extract_text
import logging

logger = logging.getLogger(__name__)

class ResumeAgent:
    def __init__(self, file_path, source):
        self.file_path = file_path
        self.source = source
        self.raw_text = extract_text(self.file_path)
        self.parser = PydanticOutputParser(pydantic_object=ResumeData)
        self.prompt = PromptTemplate(
            template="""
            You are a world-class talent acquisition analyst responsible for parsing resumes with extreme accuracy for a major tech company. Your task is to perform a deep, mindful extraction of the provided resume text.

            <CRITICAL INSTRUCTIONS>
            1.  Analyze the entire <RESUME_TEXT> provided below.
            2.  Extract all the fields listed in the JSON format instructions. Be comprehensive.
            3.  For `employee_id`: Search for an explicit Employee ID or Reference Number. Look for labels like "Employee ID:", "Emp #", "Reference Number:", "Ref:", "Candidate ID:". Extract the value immediately following the label. If no such explicit ID is found, YOU MUST return null for this field. Do not guess or infer it from an email address.
            4.  For `companies`: Extract a list of all companies the candidate has worked for. Be thorough.
            5.  For `grade_level`: Look for specific corporate grades like 'C1', 'C2', 'C3A', 'C3B', 'C4', 'C5'. If not explicitly mentioned, return null.
            6.  For `designation`: Find the most recent official job title that matches one of these: 'AC', 'ASE ITA', 'AST Assistant consultant', 'ASC (Associate Consultant)', 'Consultant', 'Sr. Consultant', 'Principal Consultant'. If none match exactly, use the most senior job title mentioned.
            7.  For `role`: Identify the specific, functional role. Examples: 'LLM engineer', 'Cloud architect', 'Technical architect', 'Solution Architect', 'Enterprise Architect', 'Principal Architect', 'Manager', 'Program Manager', 'Group Program Manager'.
            8.  For `preferences`: Create a dictionary of the candidate's stated preferences. Look for clues about preferred location, geography, citizenship, or willingness to travel. Example: {{"Location": "New York Only", "Citizenship": "US Citizen"}}.
            9.  For `key_accomplishments`: Identify 2-3 of the most impactful, quantifiable achievements. Focus on results, numbers, and project outcomes. This must be a list of strings.
            10. Your entire response MUST be a single, raw JSON object. Do not include any other text, explanations, or markdown. Start with `{{` and end with `}}`.
            </CRITICAL INSTRUCTIONS>

            {format_instructions}

            <RESUME_TEXT>
            {resume_text}
            </RESUME_TEXT>
            """,
            input_variables=["resume_text"],
            partial_variables={"format_instructions": self.parser.get_format_instructions()}
        )

    def _invoke_llm(self):
        """Helper to invoke the LLM chain and handle parsing with retries."""
        chain = self.prompt | llm
        try:
            ai_message = chain.invoke({"resume_text": self.raw_text}, config={"request_timeout": 180})
            raw_output_str = ai_message.content
            try:
                return self.parser.parse(raw_output_str)
            except OutputParserException as e:
                logger.warning(f"AGENT-WARNING: Initial parsing failed. Attempting self-correction. Error: {e}")
                fixing_parser = OutputFixingParser.from_llm(parser=self.parser, llm=llm)
                return fixing_parser.parse(raw_output_str)
        except Exception as e:
            logger.critical(f"CRITICAL: LLM invocation or parsing failed for {self.file_path}. Error: {e}")
            return None

    def preview_extract(self) -> dict | None:
        """Performs AI extraction for preview without saving to the database."""
        llm_output = self._invoke_llm()
        if llm_output:
            return llm_output.model_dump()
        return {"name": "Extraction Failed", "role": "Could not parse file content."}

    def run(self, resume_id: int):
        """Performs AI extraction and saves the result to the database."""
        llm_output = self._invoke_llm()

        if not llm_output or not llm_output.name:
            raise Exception("AI returned invalid or empty critical data even after correction.")
        
        # <<< START OF CHANGE: Insider/Outsider classification logic >>>
        candidate_type = "Outsider" # Default value
        employee_id = llm_output.employee_id
        companies = llm_output.companies or []

        # Condition 1: Employee ID is present and consists only of digits.
        is_valid_id = employee_id is not None and employee_id.isdigit()
        
        # Condition 2: "TCS" is mentioned in the list of companies (case-insensitive).
        is_tcs_employee = any("tcs" in str(company).lower() for company in companies)

        if is_valid_id and is_tcs_employee:
            candidate_type = "Insider"
        # <<< END OF CHANGE >>>

        try:
            with get_db_connection() as conn, conn.cursor() as cur:
                # <<< START OF CHANGE: Added candidate_type to the UPDATE query >>>
                cur.execute(
                    """UPDATE resumes SET name=%s, email=%s, phone=%s, experience_summary=%s, employee_id=%s, 
                                        relocation_status=%s, experience_years=%s, key_accomplishments=%s,
                                        location=%s, companies=%s, education=%s,
                                        grade_level=%s, designation=%s, role=%s, preferences=%s,
                                        candidate_type=%s
                       WHERE resume_id = %s""",
                    (llm_output.name, llm_output.email, llm_output.phone, llm_output.experience_summary, employee_id, 
                     llm_output.relocation_status, llm_output.experience_years, json.dumps(llm_output.key_accomplishments or []),
                     llm_output.location, json.dumps(companies), json.dumps(llm_output.education or []),
                     llm_output.grade_level, llm_output.designation, llm_output.role, json.dumps(llm_output.preferences or {}),
                     candidate_type,
                     resume_id)
                )
                # <<< END OF CHANGE >>>

                skills = llm_output.detailed_skills
                cur.execute(
                    """INSERT INTO skills (resume_id, technical_skills, business_skills, industry_skills, experience_types, 
                                        roles, niche_skills, traction_skills, skill_proficiency, skill_experience)
                       VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                       ON CONFLICT (resume_id) DO UPDATE SET
                       technical_skills = EXCLUDED.technical_skills, business_skills = EXCLUDED.business_skills,
                       industry_skills = EXCLUDED.industry_skills, experience_types = EXCLUDED.experience_types,
                       roles = EXCLUDED.roles, niche_skills = EXCLUDED.niche_skills, traction_skills = EXCLUDED.traction_skills,
                       skill_proficiency = EXCLUDED.skill_proficiency, skill_experience = EXCLUDED.skill_experience""",
                    (resume_id, json.dumps(skills.technical_skills or []), json.dumps(skills.business_skills or []),
                     json.dumps(skills.industry_skills or []), json.dumps(skills.experience_types or []),
                     json.dumps(skills.roles or []), json.dumps(skills.niche_skills or []), 
                     json.dumps(skills.traction_skills or []), json.dumps(skills.skill_proficiency or {}),
                     json.dumps(skills.skill_experience or {}))
                )
        except Exception as e:
            logger.critical(f"CRITICAL: Database save failed for {self.file_path}. Error: {e}"); raise
        
        return {"status": "success"}






