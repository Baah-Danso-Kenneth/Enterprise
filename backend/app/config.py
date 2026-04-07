import os
from dotenv import load_dotenv

load_dotenv()

class Config:
    """ Base configuration"""
    GROQ_API_KEY = os.getenv("GROQ_API_KEY")
    COHERE_API_KEY = os.getenv("COHERE_API_KEY")
    TAVILY_API_KEY = os.getenv("TAVILY_API_KEY")
    TAVILY_API_URL = os.getenv("TAVILY_API_URL")

    PRIMARY_MODEL = "llama-3.3-70b-versatile"
    FALLBACK_MODEL = "llama-3.1-8b-instant"

    DATA_PATH = "data/industry_reports.json"

    MAX_ATTEMPTS = 3
    PASS_THRESHOLD = 0.7


config = Config()