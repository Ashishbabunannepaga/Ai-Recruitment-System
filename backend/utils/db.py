

# utils/db.py

import psycopg2
import os
import logging

logger = logging.getLogger(__name__)

def get_db_connection():
    """Establishes a connection to the PostgreSQL database."""
    try:
        conn = psycopg2.connect(
            dbname=os.getenv("DB_NAME", "resume_analyzer_db1"),
            user=os.getenv("DB_USER", "postgres"),
            password=os.getenv("DB_PASSWORD", "Vishwa@0404"),
            host=os.getenv("DB_HOST", "localhost"),
            port=os.getenv("DB_PORT", "5432")
        )
        return conn
    except psycopg2.OperationalError as e:
        logger.error(f"FATAL: Could not connect to the database: {e}")
        return None

def create_tables():
    """
    Creates all tables for the application with new columns for detailed data extraction.
    """
    conn = get_db_connection()
    if not conn:
        logger.error("Aborting table creation due to failed DB connection.")
        return

    commands = (
        """
        DROP TABLE IF EXISTS "master_matches", "candidateinterviewstatus", "candidatematches", "interview_schedule", 
                             "jd_chunks", "resume_chunks", "skills", "resumes", "jobdescriptions" CASCADE;
        """,
        """
        CREATE TABLE IF NOT EXISTS resumes (
            resume_id SERIAL PRIMARY KEY,
            employee_id VARCHAR(100),
            name VARCHAR(255),
            email VARCHAR(255),
            phone VARCHAR(50),
            experience_summary TEXT,
            source VARCHAR(50),
            uploaded_by_user VARCHAR(50),
            raw_resume_path VARCHAR(255),
            upload_date TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
            status VARCHAR(50) DEFAULT 'Pending Analysis',
            expiry_date DATE DEFAULT CURRENT_DATE + INTERVAL '180 day',
            relocation_status VARCHAR(100) DEFAULT 'Not Specified',
            experience_years VARCHAR(100) DEFAULT 'Not Specified',
            key_accomplishments TEXT,
            location VARCHAR(255),
            companies JSONB,
            education TEXT,
            grade_level VARCHAR(50),
            designation VARCHAR(255),
            role VARCHAR(255),
            preferences JSONB,
            -- <<< START OF CHANGE: Added candidate_type column for Insider/Outsider status >>>
            candidate_type VARCHAR(50) DEFAULT 'Outsider'
            -- <<< END OF CHANGE >>>
        );
        """,
        """
        CREATE TABLE IF NOT EXISTS skills (
            skill_id SERIAL PRIMARY KEY,
            resume_id INTEGER UNIQUE REFERENCES resumes(resume_id) ON DELETE CASCADE,
            technical_skills JSONB,
            business_skills JSONB,
            industry_skills JSONB,
            experience_types JSONB,
            roles JSONB,
            niche_skills JSONB,
            traction_skills JSONB,
            skill_proficiency JSONB,
            skill_experience JSONB
        );
        """,
        """
        CREATE TABLE IF NOT EXISTS jobdescriptions (
            jd_id SERIAL PRIMARY KEY,
            job_name VARCHAR(255),
            required_skills JSONB,
            experience_level VARCHAR(100),
            education_requirements TEXT,
            responsibilities TEXT,
            raw_jd_path VARCHAR(255),
            account_team VARCHAR(255),
            project_name VARCHAR(255),
            uploaded_by_user VARCHAR(50),
            upload_date TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
            status VARCHAR(50) DEFAULT 'Pending Analysis',
            grade_level VARCHAR(50),
            designation VARCHAR(255),
            role VARCHAR(255),
            preferences JSONB,
            jd_classification TEXT
        );
        """,
        """ CREATE TABLE IF NOT EXISTS resume_chunks ( chunk_id SERIAL PRIMARY KEY, resume_id INTEGER REFERENCES resumes(resume_id) ON DELETE CASCADE, content TEXT NOT NULL ); """,
        """ CREATE TABLE IF NOT EXISTS jd_chunks ( chunk_id SERIAL PRIMARY KEY, jd_id INTEGER REFERENCES jobdescriptions(jd_id) ON DELETE CASCADE, content TEXT NOT NULL ); """,
        """
        CREATE TABLE IF NOT EXISTS interview_schedule (
            id SERIAL PRIMARY KEY,
            jd_id INTEGER REFERENCES jobdescriptions(jd_id) ON DELETE CASCADE,
            resume_id INTEGER REFERENCES resumes(resume_id) ON DELETE CASCADE,
            candidate_name VARCHAR(255),
            overall_status VARCHAR(50) DEFAULT 'Scheduled',
            interview_date DATE,
            oa_status VARCHAR(50) DEFAULT 'Pending',
            manager_status VARCHAR(50) DEFAULT 'Pending',
            hr_status VARCHAR(50) DEFAULT 'Pending',
            UNIQUE (jd_id, resume_id)
        );
        """,
        """
        CREATE TABLE IF NOT EXISTS master_matches (
            match_id SERIAL PRIMARY KEY,
            resume_id INTEGER REFERENCES resumes(resume_id) ON DELETE CASCADE,
            jd_id INTEGER REFERENCES jobdescriptions(jd_id) ON DELETE CASCADE,
            match_score NUMERIC(5, 2),
            UNIQUE (resume_id, jd_id)
        );
        """
    )

    try:
        with conn.cursor() as cur:
            for command in commands:
                cur.execute(command)
        conn.commit()
        logger.debug("SUCCESS: All tables created with new detailed columns.")
    except (Exception, psycopg2.DatabaseError) as error:
        logger.error(f"ERROR: Could not create tables. Reason: {error}")
        conn.rollback()
    finally:
        if conn is not None:
            conn.close()

if __name__ == '__main__':
    # You will need to run this script directly once to apply the schema changes
    # python utils/db.py
    create_tables()




