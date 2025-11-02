

    
#     # <<< START OF THE FIX: Import the correct class for Google >>>
from langchain_google_genai import ChatGoogleGenerativeAI
# <<< END OF THE FIX >>>
from config import LLM_CONFIG

# # <<< START OF THE FIX: Instantiate the Google Chat model >>>
# # This new setup is specifically for connecting to Google's Gemini models.
# # It uses different parameters than the OpenAI-compatible one.
llm = ChatGoogleGenerativeAI(
    model=LLM_CONFIG["model"],
    google_api_key=LLM_CONFIG["google_api_key"],
    temperature=0,
    # The 'convert_system_message_to_human=True' can improve reliability for some complex prompts.
)
# <<< END OF THE FIX >>>


   

# from langchain_openai import ChatOpenAI
# from config import LLM_CONFIG

# # --- THIS IS THE FIX: Reverting to your original Ollama proxy configuration ---
# # This configuration treats your internal Ollama endpoint as an OpenAI-compatible server.
# llm = ChatOpenAI(
#     api_key=LLM_CONFIG["api_key"],
#     base_url=LLM_CONFIG["base_url"],
#     model=LLM_CONFIG["model"],
#     temperature=0,
#     request_timeout=300,
#     max_retries=2
# )

