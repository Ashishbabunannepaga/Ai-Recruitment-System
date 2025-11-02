



# agents/jd_agent.py

import logging
import json
from .file_utils import extract_text
from .llm_config import llm
from .schemas import JobDescriptionData
from langchain.output_parsers import PydanticOutputParser
from langchain_core.exceptions import OutputParserException
from .prompt_loader import get_prompt # <-- ADD THIS IMPORT

logger = logging.getLogger(__name__)

class JDAgent:
    def __init__(self, file_path):
        self.file_path = file_path
        self.raw_text = extract_text(self.file_path)
        self.parser = PydanticOutputParser(pydantic_object=JobDescriptionData)
        
        # <<< START OF CHANGE: Load prompt from YAML >>>
        self.prompt = get_prompt("jd_parser").partial(
            format_instructions=self.parser.get_format_instructions()
        )
        # <<< END OF CHANGE >>>

    def _invoke_llm(self):
        """Helper to invoke the LLM chain and handle parsing."""
        chain = self.prompt | llm
        try:
            ai_message = chain.invoke({"jd_text": self.raw_text}, config={"request_timeout": 180})
            return self.parser.parse(ai_message.content)
        except Exception as e:
            logger.critical(f"CRITICAL: JD LLM invocation or parsing failed for {self.file_path}. Error: {e}")
            return None

    def preview_extract(self) -> dict | None:
        """Performs AI extraction for preview without saving to the database."""
        llm_output = self._invoke_llm()
        if llm_output:
            return llm_output.model_dump()
        return {"job_name": "Extraction Failed", "jd_classification": "Could not parse file content."}

    def run(self) -> dict | None:
        """Performs AI extraction for the background worker process."""
        logger.info(f"AGENT-DEBUG: Performing deep extraction for JD: {self.file_path}...")
        llm_output = self._invoke_llm()
        if not llm_output or not llm_output.job_name:
            raise Exception("AI returned invalid or empty critical data.")
        logger.info(f"AGENT-DEBUG: Deep extraction successful for JD: {self.file_path}.")
        return llm_output.model_dump()
        
        
        





