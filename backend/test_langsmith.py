# guaranteed_test.py
import os
import ssl
import certifi
import logging
import time
from dotenv import load_dotenv # <-- ADD THIS LINE

# --- Part 1: Load Environment Variables from .env file ---
# This is the most reliable way to load secret keys.
# It should be the VERY FIRST thing your script does.
load_dotenv() # <-- ADD THIS LINE

# --- Part 2: Hardcoded LangSmith Configuration ---
API_KEY = os.getenv("LANGCHAIN_API_KEY") # Load LangSmith key from terminal/system
PROJECT_NAME = "My Second Successful Test Project"

os.environ["LANGCHAIN_TRACING_V2"] = "true"
os.environ["LANGCHAIN_API_KEY"] = API_KEY
os.environ["LANGCHAIN_PROJECT"] = PROJECT_NAME
os.environ['SSL_CERT_FILE'] = certifi.where()

# --- Part 3: The LangChain Code (The Test) ---

# This part MUST come AFTER load_dotenv()
from langchain_google_genai import ChatGoogleGenerativeAI

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def run_guaranteed_test():
    logger.info(f"--- Starting GUARANTEED LangSmith test for project: '{PROJECT_NAME}' ---")
    
    # Verify that the LangChain API Key is set
    if not API_KEY:
        logger.error("CRITICAL: LANGCHAIN_API_KEY environment variable is NOT SET. Please set it in your terminal before running.")
        return

    # Initialize the LLM. It will AUTOMATICALLY find GOOGLE_API_KEY from the loaded .env file.
    try:
        llm = ChatGoogleGenerativeAI(model="gemini-1.5-flash-latest")
        logger.info("Successfully initialized Gemini LLM.")
    except Exception:
        logger.error("Failed to initialize Gemini LLM. Is your GOOGLE_API_KEY set correctly in your .env file?", exc_info=True)
        return

    from langchain_core.prompts import ChatPromptTemplate
    prompt = ChatPromptTemplate.from_template("Why is the sky blue? Explain it simply.")
    chain = prompt | llm

    logger.info("Invoking the chain...")

    try:
        response = chain.invoke({})
        logger.info("Successfully received a response from the LLM.")
        print("\nLLM Response:", response.content)
        
        logger.info("Waiting for 5 seconds to ensure trace has time to send...")
        time.sleep(5) 
        
        logger.info(f"Test complete. Go to the LangSmith website now. You should see a new project named '{PROJECT_NAME}'.")
    except Exception:
        logger.error("An error occurred during the LLM call.", exc_info=True)

if __name__ == "__main__":
    run_guaranteed_test()