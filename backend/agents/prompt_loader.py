


# agents/prompt_loader.py

import yaml
from pathlib import Path
from langchain.prompts import PromptTemplate

# Define the path to the prompts file relative to this file's location
PROMPTS_FILE = Path(__file__).parent / "prompts.yml"

def load_prompts():
    """Loads all prompts from the YAML file."""
    if not PROMPTS_FILE.exists():
        raise FileNotFoundError(f"Prompts file not found at {PROMPTS_FILE}")
    
    with open(PROMPTS_FILE, 'r') as f:
        return yaml.safe_load(f)

# Load prompts once when the application starts
PROMPTS = load_prompts()

def get_prompt(prompt_name: str) -> PromptTemplate:
    """
    Retrieves a specific prompt by name from the loaded prompts
    and returns it as a LangChain PromptTemplate object.
    """
    prompt_config = PROMPTS.get(prompt_name)
    if not prompt_config:
        raise ValueError(f"Prompt '{prompt_name}' not found in prompts.yml")

    return PromptTemplate(
        template=prompt_config["template"],
        input_variables=prompt_config.get("input_variables", [])
    )
    
    
    



