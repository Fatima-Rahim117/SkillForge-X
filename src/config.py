from pathlib import Path

# Main project folder
BASE_DIR = Path(__file__).resolve().parent.parent

# Data folder
DATA_DIR = BASE_DIR / "data"

# Database file
DB_PATH = DATA_DIR / "jobs.db"

# Project name
APP_NAME = "SkillForge-X"