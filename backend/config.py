
import os

# --- Database Configuration ---
DB_CONFIG = {
    "dbname": "resume_analyzer_db1",
    "user": "postgres",
    "password": "Vishwa@0404", # Your local/work DB password
    "host": "localhost",
    "port": "5432"
}

# === CHOOSE YOUR AI PROVIDER ===
# Instructions: Uncomment the provider you want to use.

# --- LLM API Configuration for GOOGLE GEMINI (Recommended) ---
# This uses Google's powerful and fast models.
LLM_CONFIG = {
    # It's highly recommended to set this as an environment variable for security.
    # On Windows: set GOOGLE_API_KEY="YOUR_API_KEY"
    # On Linux/macOS: export GOOGLE_API_KEY="YOUR_API_KEY"
    
    # <<< START OF THE FIX: Add your API key here >>>
    "google_api_key": os.getenv("GOOGLE_API_KEY", "AIzaSyAFhT50o8uEmTHYvfdHYzFdegEevEeIt24"),
    # <<< END OF THE FIX >>>
    
    # "gemini-1.5-flash-latest" is extremely fast and capable.
    "model": "gemini-2.5-flash"
}

# --- LLM API Configuration for OLLAMA (Your Work Desktop) ---
# To use this, comment out the Google block above and uncomment this block.
# LLM_CONFIG = {
#     "api_key": "ollama", 
#     "base_url": "http://10.138.77.108:4000/v1",
#     "model": "gemma:2b"
# }


ANALYST_LLM_CONFIG = {
    "api_key": os.getenv("GROQ_API_KEY", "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"),
    "base_url": "https://api.groq.com/openai/v1",
    "model": "llama-3.1-8b-instant" 
}
# --- File Upload Configuration ---
UPLOAD_FOLDER_RESUMES = 'uploads/resumes'
UPLOAD_FOLDER_JDS = 'uploads/jds'



