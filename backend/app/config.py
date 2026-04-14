import os
from dotenv import load_dotenv

load_dotenv()

class Config:
    """ Base configuration"""
    GROQ_API_KEY = os.getenv("GROQ_API_KEY")
    COHERE_API_KEY = os.getenv("COHERE_API_KEY")
    TAVILY_API_KEY = os.getenv("TAVILY_API_KEY")

    PRIMARY_MODEL = "llama-3.3-70b-versatile"
    FALLBACK_MODEL = "llama-3.1-8b-instant"

    DATA_PATH = "data/industry_reports.json"

    MAX_ATTEMPTS = 3
    PASS_THRESHOLD = 0.7


    def validate(self):
        missing = [k for k in ["GROQ_API_KEY", "COHERE_API_KEY", "TAVILY_API_KEY"] if getattr(self, k) is None]
        if missing:
            raise ValueError(f"Missing required env vars: {missing}")


config = Config()
config.validate()