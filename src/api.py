"""
FastAPI Application - RESTful API for Compliance Checking
"""

import os
import uuid
from datetime import datetime
from typing import Optional
from fastapi import FastAPI, File, UploadFile, HTTPException, Form
from fastapi.responses import HTMLResponse, FileResponse, JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from pathlib import Path

from src.models import (
    ComplianceReport, DocumentUploadResponse, HealthCheckResponse
)
from src.compliance_service import get_compliance_service
from src.report_generator import get_report_generator
from src.database import get_statutory_db
from src.config import config
from src.logger import get_logger

logger = get_logger()

# Initialize FastAPI app
app = FastAPI(
    title=config.app_name,
    version=config.version,
    description="AI-Powered Legal Document Analyzer for Sri Lankan Civil Law - Component 4: Automated Civil Compliance Auditor",
    docs_url="/docs",
    redoc_url="/redoc"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize services
compliance_service = get_compliance_service()
report_generator = get_report_generator()
statutory_db = get_statutory_db()

# Storage for uploaded files
UPLOAD_DIR = config.upload_dir
UPLOAD_DIR.mkdir(exist_ok=True, parents=True)


@app.on_event("startup")
async def startup_event():
    """Initialize application on startup"""
    logger.info(f"Starting {config.app_name} v{config.version}")
    
    # Load statutory rules if not already loaded
    rule_count = statutory_db.get_rule_count()
    if rule_count == 0:
        logger.info("Loading statutory rules from dataset...")
        try:
            loaded = statutory_db.load_from_csv()
            logger.info(f"Loaded {loaded} statutory rules")
        except Exception as e:
            logger.warning(f"Could not load statutory rules: {e}")
    else:
        logger.info(f"Statutory database contains {rule_count} rules")


@app.on_event("shutdown")
async def shutdown_event():
    """Cleanup on shutdown"""
    logger.info("Shutting down application")
    statutory_db.close()


@app.get("/", response_class=HTMLResponse)
async def root():
    """Root endpoint with API information"""
    html_content = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <title>{config.app_name}</title>
        <style>
            body {{
                font-family: Arial, sans-serif;
                max-width: 800px;
                margin: 50px auto;
                padding: 20px;
                background: #f5f5f5;
            }}
            .container {{
                background: white;
                padding: 40px;
                border-radius: 10px;
                box-shadow: 0 2px 10px rgba(0,0,0,0.1);
            }}
            h1 {{
                color: #2c3e50;
                border-bottom: 3px solid #3498db;
                padding-bottom: 10px;
            }}
            .endpoint {{
                background: #ecf0f1;
                padding: 15px;
                margin: 10px 0;
                border-radius: 5px;
                border-left: 4px solid #3498db;
            }}
            code {{
                background: #34495e;
                color: #ecf0f1;
                padding: 2px 6px;
                border-radius: 3px;
            }}
        </style>
    </head>
    <body>
        <div class="container">
            <h1>🔍 {config.app_name}</h1>
            <p><strong>Version:</strong> {config.version}</p>
            <p><strong>Environment:</strong> {config.environment}</p>
            
            <h2>API Endpoints</h2>
            
            <div class="endpoint">
                <h3>POST /analyze</h3>
                <p>Upload and analyze a contract document for legal compliance</p>
                <code>curl -X POST -F "file=@contract.pdf" http://localhost:8000/analyze</code>
            </div>
            
            <div class="endpoint">
                <h3>GET /report/{{report_id}}</h3>
                <p>Retrieve a generated compliance report</p>
            </div>
            
            <div class="endpoint">
                <h3>GET /health</h3>
                <p>Check API health status</p>
            </div>
            
            <div class="endpoint">
                <h3>GET /statutory-rules</h3>
                <p>List all statutory rules in database</p>
            </div>
            
            <h2>Documentation</h2>
            <p>
                <a href="/docs" style="color: #3498db;">Interactive API Documentation (Swagger UI)</a><br>
                <a href="/redoc" style="color: #3498db;">Alternative Documentation (ReDoc)</a>
            </p>
            
            <hr style="margin: 30px 0;">
            <p style="text-align: center; color: #7f8c8d; font-size: 0.9em;">
                AI-Powered Legal Document Analyzer for Civil Litigation in Sri Lanka<br>
                Component 4: Automated Civil Compliance Auditor
            </p>
        </div>
    </body>
    </html>
    """
    return HTMLResponse(content=html_content)


@app.get("/health", response_model=HealthCheckResponse)
async def health_check():
    """Health check endpoint"""
    rule_count = statutory_db.get_rule_count()
    
    return HealthCheckResponse(
        status="healthy",
        version=config.version,
        timestamp=datetime.now(),
        services={
            "api": "running",
            "statutory_db": f"loaded ({rule_count} rules)",
            "nli_engine": "ready",
            "document_processor": "ready"
        }
    )


@app.post("/analyze", response_model=ComplianceReport)
async def analyze_document(
    file: UploadFile = File(..., description="Contract document (PDF, Image, DOCX)"),
    document_type: Optional[str] = Form(default="general", description="Type: employment, rental, consumer, general")
):
    """
    Analyze uploaded contract document for legal compliance
    
    - Extracts text and clauses from document
    - Compares against Sri Lankan statutory provisions
    - Generates compliance report with red flags
    """
    logger.info(f"Received file upload: {file.filename}")
    
    try:
        # Read file content
        file_content = await file.read()
        
        # Validate file
        from src.document_processor import get_document_processor
        processor = get_document_processor()
        is_valid, error_msg = processor.validate_file(file.filename, len(file_content))
        
        if not is_valid:
            raise HTTPException(status_code=400, detail=error_msg)
        
        # Process document and generate report
        report = await compliance_service.process_document(
            file_content,
            file.filename,
            document_type
        )
        
        # Generate HTML report
        html_path = report_generator.generate_html_report(report)
        logger.info(f"HTML report generated: {html_path}")
        
        return report
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error analyzing document: {e}")
        raise HTTPException(status_code=500, detail=f"Analysis failed: {str(e)}")


@app.get("/report/{report_id}")
async def get_report(report_id: str):
    """Retrieve HTML compliance report by ID"""
    report_path = config.reports_dir / f"{report_id}.html"
    
    if not report_path.exists():
        raise HTTPException(status_code=404, detail=f"Report {report_id} not found")
    
    return FileResponse(
        path=report_path,
        media_type="text/html",
        filename=f"{report_id}.html"
    )


@app.get("/statutory-rules")
async def get_statutory_rules(
    domain: Optional[str] = None,
    limit: int = 100
):
    """
    Get statutory rules from database
    
    Query Parameters:
    - domain: Filter by legal domain (Employment, Rental, Consumer, etc.)
    - limit: Maximum number of rules to return
    """
    from src.models import LegalDomain
    
    try:
        if domain:
            try:
                domain_enum = LegalDomain(domain)
                rules = statutory_db.get_all_rules(domain=domain_enum)
            except ValueError:
                raise HTTPException(status_code=400, detail=f"Invalid domain: {domain}")
        else:
            rules = statutory_db.get_all_rules()
        
        # Limit results
        rules = rules[:limit]
        
        return {
            "count": len(rules),
            "rules": [
                {
                    "id": rule.id,
                    "premise": rule.premise,
                    "statute_name": rule.statute_name,
                    "domain": rule.domain.value
                }
                for rule in rules
            ]
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error retrieving statutory rules: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/stats")
async def get_statistics():
    """Get system statistics"""
    rule_count = statutory_db.get_rule_count()
    report_count = len(list(config.reports_dir.glob("*.html")))
    
    return {
        "statutory_rules": rule_count,
        "reports_generated": report_count,
        "supported_formats": config.document_processing.supported_formats,
        "max_file_size_mb": config.document_processing.max_file_size_mb
    }


# Error handlers
@app.exception_handler(404)
async def not_found_handler(request, exc):
    return JSONResponse(
        status_code=404,
        content={"error": "Resource not found", "detail": str(exc.detail)}
    )


@app.exception_handler(500)
async def internal_error_handler(request, exc):
    logger.error(f"Internal server error: {exc}")
    return JSONResponse(
        status_code=500,
        content={"error": "Internal server error", "detail": "An unexpected error occurred"}
    )


if __name__ == "__main__":
    import uvicorn
    
    uvicorn.run(
        "api:app",
        host=config.api_host,
        port=config.api_port,
        reload=config.debug,
        log_level="info"
    )
