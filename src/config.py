"""
Configuration Management Module
Loads and validates application settings from environment variables and config files
"""

import os
from pathlib import Path
from typing import Dict, List, Any
from pydantic import BaseModel, Field, validator
from dotenv import load_dotenv
import yaml

# Load environment variables
load_dotenv()

# Base paths
BASE_DIR = Path(__file__).parent.parent
DATA_DIR = BASE_DIR / "data"
LOGS_DIR = BASE_DIR / "logs"
REPORTS_DIR = BASE_DIR / "reports"
UPLOAD_DIR = BASE_DIR / "uploads"


class DatabaseConfig(BaseModel):
    """Database configuration settings"""
    url: str = Field(default=os.getenv("DATABASE_URL", "sqlite:///./data/compliance.db"))
    pool_size: int = Field(default=int(os.getenv("DATABASE_POOL_SIZE", "10")))
    max_overflow: int = Field(default=int(os.getenv("DATABASE_MAX_OVERFLOW", "20")))


class NLIModelConfig(BaseModel):
    """NLI Model configuration"""
    model_name: str = Field(default=os.getenv("NLI_MODEL_NAME", "microsoft/deberta-v3-base"))
    model_path: str = Field(default=os.getenv("NLI_MODEL_PATH", "./models/nli_model"))
    embedding_model: str = Field(default=os.getenv("EMBEDDING_MODEL", "sentence-transformers/all-MiniLM-L6-v2"))
    use_gpu: bool = Field(default=os.getenv("USE_GPU", "False").lower() == "true")
    batch_size: int = 16
    max_seq_length: int = 512


class ComplianceThresholds(BaseModel):
    """Compliance classification thresholds"""
    contradiction: float = Field(default=float(os.getenv("CONTRADICTION_THRESHOLD", "0.75")))
    neutral: float = Field(default=float(os.getenv("NEUTRAL_THRESHOLD", "0.50")))
    entailment: float = Field(default=float(os.getenv("ENTAILMENT_THRESHOLD", "0.70")))


class DocumentProcessingConfig(BaseModel):
    """Document processing settings"""
    max_file_size_mb: int = Field(default=int(os.getenv("MAX_FILE_SIZE_MB", "50")))
    supported_formats: List[str] = Field(default=["pdf", "png", "jpg", "jpeg", "docx"])
    tesseract_path: str = Field(default=os.getenv("TESSERACT_PATH", ""))
    ocr_language: str = "eng"
    ocr_dpi: int = 300


class AppConfig(BaseModel):
    """Main application configuration"""
    app_name: str = Field(default=os.getenv("APP_NAME", "Agreement Compliance Checker"))
    version: str = Field(default=os.getenv("APP_VERSION", "1.0.0"))
    environment: str = Field(default=os.getenv("ENVIRONMENT", "development"))
    debug: bool = Field(default=os.getenv("DEBUG", "True").lower() == "true")
    
    # API Settings
    api_host: str = Field(default=os.getenv("API_HOST", "0.0.0.0"))
    api_port: int = Field(default=int(os.getenv("API_PORT", "8000")))
    api_workers: int = Field(default=int(os.getenv("API_WORKERS", "4")))
    
    # Sub-configurations
    database: DatabaseConfig = DatabaseConfig()
    nli_model: NLIModelConfig = NLIModelConfig()
    compliance: ComplianceThresholds = ComplianceThresholds()
    document_processing: DocumentProcessingConfig = DocumentProcessingConfig()
    
    # Paths
    data_dir: Path = DATA_DIR
    logs_dir: Path = LOGS_DIR
    reports_dir: Path = REPORTS_DIR
    upload_dir: Path = UPLOAD_DIR


def load_yaml_config(config_path: Path = BASE_DIR / "config.yaml") -> Dict[str, Any]:
    """Load configuration from YAML file"""
    if config_path.exists():
        with open(config_path, 'r') as f:
            return yaml.safe_load(f)
    return {}


# Global configuration instance
config = AppConfig()
yaml_config = load_yaml_config()


def get_config() -> AppConfig:
    """Get application configuration instance"""
    return config


def get_yaml_config() -> Dict[str, Any]:
    """Get YAML configuration dictionary"""
    return yaml_config
