"""
Example Script: Analyzing a Contract Document
Demonstrates how to use the compliance checker programmatically
"""

import asyncio
from pathlib import Path
import sys

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.compliance_service import get_compliance_service
from src.report_generator import get_report_generator
from src.database import get_statutory_db
from src.logger import get_logger

logger = get_logger()


async def analyze_sample_contract():
    """Example: Analyze a sample contract"""
    
    # Initialize services
    logger.info("Initializing services...")
    
    # Load statutory database
    db = get_statutory_db()
    if db.get_rule_count() == 0:
        logger.info("Loading statutory rules...")
        db.load_from_csv()
    
    # Create sample contract text (simulated)
    sample_contract = """
    EMPLOYMENT AGREEMENT
    
    1. WORKING HOURS
    The Employee agrees to work up to 12 hours per day, 7 days per week as required by the Employer.
    
    2. ANNUAL LEAVE
    The Employee shall be entitled to 14 days of paid annual leave per year.
    
    3. TERMINATION
    The Employer may terminate this agreement at any time without notice or reason.
    
    4. MATERNITY LEAVE
    Female employees waive all rights to maternity leave and benefits.
    
    5. SALARY
    The Employee shall receive a monthly salary of LKR 15,000.
    
    6. OVERTIME
    No overtime payment shall be provided regardless of hours worked.
    """
    
    # Convert to bytes (simulating file upload)
    file_content = sample_contract.encode('utf-8')
    filename = "sample_employment_contract.txt"
    
    # Analyze document
    logger.info(f"Analyzing {filename}...")
    compliance_service = get_compliance_service()
    
    report = await compliance_service.process_document(
        file_content,
        filename,
        document_type="employment"
    )
    
    # Display results
    print("\n" + "="*60)
    print("COMPLIANCE ANALYSIS RESULTS")
    print("="*60)
    
    print(f"\nDocument: {report.document_name}")
    print(f"Report ID: {report.report_id}")
    
    print(f"\n--- SUMMARY ---")
    print(f"Total Clauses: {report.summary.total_clauses}")
    print(f"✓ Compliant: {report.summary.compliant_count}")
    print(f"⚠ Ambiguous: {report.summary.ambiguous_count}")
    print(f"✗ Non-Compliant: {report.summary.non_compliant_count}")
    print(f"\nCompliance Rate: {report.summary.compliance_rate:.1f}%")
    print(f"Risk Score: {report.summary.risk_score:.1f}/100")
    
    # Show red flags
    if report.red_flags:
        print(f"\n--- RED FLAGS ({len(report.red_flags)}) ---")
        for i, flag in enumerate(report.red_flags, 1):
            print(f"\n{i}. {flag.clause_text[:80]}...")
            print(f"   Issue: {flag.explanation[:100]}...")
            print(f"   Statute: {flag.matched_statute}")
    
    # Show recommendations
    print(f"\n--- RECOMMENDATIONS ---")
    for i, rec in enumerate(report.recommendations, 1):
        print(f"{i}. {rec}")
    
    # Generate HTML report
    print(f"\n--- GENERATING REPORT ---")
    report_gen = get_report_generator()
    html_path = report_gen.generate_html_report(report)
    print(f"HTML Report saved to: {html_path}")
    
    print("\n" + "="*60 + "\n")


async def batch_analysis():
    """Example: Analyze multiple documents"""
    
    # This would analyze multiple contracts in batch
    documents = [
        # ("path/to/contract1.pdf", "employment"),
        # ("path/to/contract2.pdf", "rental"),
    ]
    
    compliance_service = get_compliance_service()
    
    for doc_path, doc_type in documents:
        logger.info(f"Processing {doc_path}...")
        
        with open(doc_path, 'rb') as f:
            content = f.read()
        
        report = await compliance_service.process_document(
            content,
            Path(doc_path).name,
            doc_type
        )
        
        print(f"{Path(doc_path).name}: {report.summary.compliance_rate:.1f}% compliant")


if __name__ == "__main__":
    # Run example analysis
    asyncio.run(analyze_sample_contract())
    
    # Uncomment to run batch analysis
    # asyncio.run(batch_analysis())
