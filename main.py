"""
Main Application Entry Point
"""

import sys
import argparse
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent))

from src.config import config
from src.logger import get_logger
from src.database import get_statutory_db

logger = get_logger()


def initialize_database():
    """Initialize and load statutory rules database"""
    logger.info("Initializing statutory rules database...")
    
    db = get_statutory_db()
    rule_count = db.get_rule_count()
    
    if rule_count == 0:
        logger.info("Loading statutory rules from CSV dataset...")
        try:
            loaded = db.load_from_csv()
            logger.info(f"Successfully loaded {loaded} statutory rules")
        except Exception as e:
            logger.error(f"Failed to load statutory rules: {e}")
            logger.warning("Application will continue but compliance checking may be limited")
    else:
        logger.info(f"Database already contains {rule_count} statutory rules")


def run_api_server():
    """Start FastAPI server"""
    import uvicorn
    
    logger.info(f"Starting {config.app_name} API server...")
    logger.info(f"Environment: {config.environment}")
    logger.info(f"Debug mode: {config.debug}")
    
    uvicorn.run(
        "src.api:app",
        host=config.api_host,
        port=config.api_port,
        reload=config.debug,
        log_level="info"
    )


def run_cli_analysis(file_path: str, document_type: str = "general"):
    """Run compliance analysis from command line"""
    from src.compliance_service import get_compliance_service
    from src.report_generator import get_report_generator
    import asyncio
    
    logger.info(f"Analyzing document: {file_path}")
    
    file_path_obj = Path(file_path)
    if not file_path_obj.exists():
        logger.error(f"File not found: {file_path}")
        return
    
    # Read file
    with open(file_path_obj, 'rb') as f:
        file_content = f.read()
    
    # Analyze
    service = get_compliance_service()
    report = asyncio.run(service.process_document(
        file_content,
        file_path_obj.name,
        document_type
    ))
    
    # Generate HTML report
    generator = get_report_generator()
    html_path = generator.generate_html_report(report)
    
    logger.info(f"Analysis complete!")
    logger.info(f"Compliance rate: {report.summary.compliance_rate:.1f}%")
    logger.info(f"Risk score: {report.summary.risk_score:.1f}")
    logger.info(f"Red flags: {len(report.red_flags)}")
    logger.info(f"Report saved to: {html_path}")
    
    print(f"\n{'='*60}")
    print(f"COMPLIANCE ANALYSIS COMPLETE")
    print(f"{'='*60}")
    print(f"Document: {file_path_obj.name}")
    print(f"Total Clauses: {report.summary.total_clauses}")
    print(f"Compliant: {report.summary.compliant_count} (Green)")
    print(f"Ambiguous: {report.summary.ambiguous_count} (Yellow)")
    print(f"Non-Compliant: {report.summary.non_compliant_count} (Red)")
    print(f"\nCompliance Rate: {report.summary.compliance_rate:.1f}%")
    print(f"Risk Score: {report.summary.risk_score:.1f}/100")
    print(f"\nReport: {html_path}")
    print(f"{'='*60}\n")


def main():
    """Main entry point"""
    parser = argparse.ArgumentParser(
        description="AI-Powered Legal Document Analyzer - Compliance Auditor"
    )
    
    parser.add_argument(
        "mode",
        choices=["server", "analyze", "init-db"],
        help="Operation mode: server (start API), analyze (CLI analysis), init-db (initialize database)"
    )
    
    parser.add_argument(
        "--file",
        help="Path to document file (for analyze mode)"
    )
    
    parser.add_argument(
        "--type",
        default="general",
        choices=["employment", "rental", "consumer", "general"],
        help="Document type (for analyze mode)"
    )
    
    args = parser.parse_args()
    
    # Ensure directories exist
    config.data_dir.mkdir(exist_ok=True, parents=True)
    config.logs_dir.mkdir(exist_ok=True, parents=True)
    config.reports_dir.mkdir(exist_ok=True, parents=True)
    config.upload_dir.mkdir(exist_ok=True, parents=True)
    
    if args.mode == "init-db":
        initialize_database()
    
    elif args.mode == "server":
        initialize_database()
        run_api_server()
    
    elif args.mode == "analyze":
        if not args.file:
            logger.error("--file argument required for analyze mode")
            parser.print_help()
            return
        
        initialize_database()
        run_cli_analysis(args.file, args.type)
    
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
