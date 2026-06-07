#configurations.py
import os
from dotenv import load_dotenv

# Find and load the .env file from the root directory
load_dotenv()

# Extract the environment variables
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
TAVILY_API_KEY = os.getenv("TAVILY_API_KEY")

# Optional validation check to ensure keys loaded correctly
if not GEMINI_API_KEY or not TAVILY_API_KEY:
    raise ValueError("Missing API Keys! Please check your .env file.")