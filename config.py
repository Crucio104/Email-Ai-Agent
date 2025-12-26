import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Email Configuration
EMAIL_USER = os.getenv("EMAIL_USER")
EMAIL_PASS = os.getenv("EMAIL_PASS")
IMAP_SERVER = os.getenv("IMAP_SERVER", "imap.gmail.com")

# LLM Configuration
# LLM Configuration
LLM_API_URL = os.getenv("LLM_API_URL", "http://localhost:1234/v1/chat/completions")
LLM_MODEL = os.getenv("LLM_MODEL", "local-model")

# Application Settings
MAX_EMAILS_TO_FETCH = 10  # Number of recent emails to check
CHECK_INTERVAL_SECONDS = 600 # Check every 10 minutes in background mode
