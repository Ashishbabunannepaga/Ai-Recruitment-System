
# agents/schemas.py

from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Union

class InitialResumeData(BaseModel):
    name: str; email: str; phone: str; experience_years: Optional[str]
    location: Optional[str]; companies: Optional[List[str]]; education: Optional[List[str]]

class DetailedSkillsData(BaseModel):
    technical_skills: List[str]; business_skills: Optional[List[str]] = None
    industry_skills: Optional[List[str]] = None; experience_types: Optional[List[str]] = None
    roles: Optional[List[str]] = None; niche_skills: Optional[List[str]] = None
    traction_skills: Optional[List[str]] = None; skill_proficiency: Optional[Dict[str, str]] = None
    skill_experience: Optional[Dict[str, str]] = None

class ResumeData(InitialResumeData):
    employee_id: Optional[str] = None; experience_summary: Optional[str] = None
    relocation_status: Optional[str] = None; key_accomplishments: Optional[List[str]] = None
    detailed_skills: DetailedSkillsData
    grade_level: Optional[str] = Field(description="The candidate's grade or level, such as C1, C2, C3A, C3B, C4, C5. Return null if not found.")
    designation: Optional[str] = Field(description="The candidate's official designation, e.g., 'Associate Consultant', 'Sr. Consultant'.")
    role: Optional[str] = Field(description="The candidate's specific role, e.g., 'LLM Engineer', 'Cloud Architect'.")
    preferences: Optional[Dict[str, str]] = Field(description="A dictionary of preferences like {'Location': 'Open to travel', 'Citizenship': 'US Citizen'}.")

class JobDescriptionData(BaseModel):
    job_name: str; required_skills: List[str]; experience_level: Optional[str]
    # FIX: Use Union and set a default value of None to handle missing keys from the LLM.
    education_requirements: Optional[Union[str, List[str]]] = None
    responsibilities: Optional[Union[str, List[str]]] = None
    grade_level: Optional[str] = Field(description="The required grade or level for the role, such as C1, C2, C3A, C3B, C4, C5.")
    designation: Optional[str] = Field(description="The official designation for the role, e.g., 'Consultant', 'Principal Consultant'.")
    role: Optional[str] = Field(description="The specific role, e.g., 'Solution Architect', 'Program Manager'.")
    preferences: Optional[Dict[str, str]] = Field(description="A dictionary of required preferences like {'Geography': 'USA', 'Citizenship': 'Any'}.")
    jd_classification: Optional[str] = Field(description="A brief classification of the JD, e.g., 'Technical Leadership Role for Cloud Solutions'.")

class RagScoreData(BaseModel):
    """A lean model for extracting only the match score from the background RAG agent."""
    match_score: int = Field(description="An estimated match score percentage (0-100) based on overall fit.")
    
    
    

