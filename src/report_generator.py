"""
HTML Report Generator
Generates professional HTML compliance reports with visual indicators
"""

from datetime import datetime
from typing import Dict, Any
from pathlib import Path

from src.models import ComplianceReport, ComplianceLevel
from src.config import config
from src.logger import get_logger

logger = get_logger()


class ReportGenerator:
    """Generates formatted compliance reports"""
    
    def __init__(self):
        """Initialize report generator"""
        self.report_dir = config.reports_dir
        self.report_dir.mkdir(exist_ok=True, parents=True)
    
    def generate_html_report(self, report: ComplianceReport) -> str:
        """
        Generate HTML compliance report
        
        Args:
            report: ComplianceReport object
            
        Returns:
            Path to generated HTML file
        """
        logger.info(f"Generating HTML report: {report.report_id}")
        
        html_content = self._build_html(report)
        
        # Save to file
        filename = f"{report.report_id}.html"
        filepath = self.report_dir / filename
        
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(html_content)
        
        logger.info(f"Report saved to: {filepath}")
        return str(filepath)
    
    def _build_html(self, report: ComplianceReport) -> str:
        """Build HTML content"""
        
        html = f"""
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Compliance Report - {report.report_id}</title>
    <style>
        {self._get_css()}
    </style>
</head>
<body>
    <div class="container">
        {self._build_header(report)}
        {self._build_executive_summary(report)}
        {self._build_risk_assessment(report)}
        {self._build_red_flags_section(report)}
        {self._build_clause_analysis(report)}
        {self._build_recommendations(report)}
        {self._build_footer()}
    </div>
</body>
</html>
"""
        return html
    
    def _get_css(self) -> str:
        """Return CSS styling"""
        return """
        * {
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }
        
        body {
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            line-height: 1.6;
            color: #333;
            background-color: #f5f5f5;
            padding: 20px;
        }
        
        .container {
            max-width: 1200px;
            margin: 0 auto;
            background: white;
            padding: 40px;
            box-shadow: 0 2px 10px rgba(0,0,0,0.1);
        }
        
        h1, h2, h3 {
            color: #2c3e50;
            margin-bottom: 15px;
        }
        
        h1 {
            border-bottom: 4px solid #3498db;
            padding-bottom: 10px;
            margin-bottom: 30px;
        }
        
        h2 {
            color: #2980b9;
            margin-top: 40px;
            margin-bottom: 20px;
            padding-bottom: 10px;
            border-bottom: 2px solid #ecf0f1;
        }
        
        .header {
            margin-bottom: 40px;
        }
        
        .meta-info {
            background: #ecf0f1;
            padding: 15px;
            border-radius: 5px;
            margin-bottom: 30px;
        }
        
        .meta-info p {
            margin: 5px 0;
        }
        
        .summary-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
            gap: 20px;
            margin: 30px 0;
        }
        
        .stat-card {
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            padding: 20px;
            border-radius: 10px;
            text-align: center;
            box-shadow: 0 4px 6px rgba(0,0,0,0.1);
        }
        
        .stat-card h3 {
            color: white;
            font-size: 2.5em;
            margin-bottom: 10px;
        }
        
        .stat-card p {
            font-size: 1em;
            opacity: 0.9;
        }
        
        .stat-card.green {
            background: linear-gradient(135deg, #11998e 0%, #38ef7d 100%);
        }
        
        .stat-card.yellow {
            background: linear-gradient(135deg, #f093fb 0%, #f5576c 100%);
        }
        
        .stat-card.red {
            background: linear-gradient(135deg, #fa709a 0%, #fee140 100%);
        }
        
        .risk-meter {
            width: 100%;
            height: 50px;
            background: linear-gradient(to right, #2ecc71, #f1c40f, #e74c3c);
            border-radius: 25px;
            position: relative;
            margin: 20px 0;
            box-shadow: inset 0 2px 5px rgba(0,0,0,0.2);
        }
        
        .risk-indicator {
            position: absolute;
            top: -10px;
            width: 20px;
            height: 70px;
            background: #2c3e50;
            border-radius: 5px;
            box-shadow: 0 2px 5px rgba(0,0,0,0.3);
        }
        
        .risk-labels {
            display: flex;
            justify-content: space-between;
            margin-top: 10px;
            font-size: 0.9em;
            color: #7f8c8d;
        }
        
        .clause-card {
            background: white;
            border: 1px solid #ddd;
            border-radius: 8px;
            padding: 20px;
            margin: 15px 0;
            box-shadow: 0 2px 4px rgba(0,0,0,0.05);
        }
        
        .clause-card.green {
            border-left: 5px solid #2ecc71;
        }
        
        .clause-card.yellow {
            border-left: 5px solid #f39c12;
        }
        
        .clause-card.red {
            border-left: 5px solid #e74c3c;
        }
        
        .clause-header {
            display: flex;
            justify-content: space-between;
            align-items: center;
            margin-bottom: 15px;
        }
        
        .compliance-badge {
            display: inline-block;
            padding: 5px 15px;
            border-radius: 20px;
            font-size: 0.85em;
            font-weight: bold;
            text-transform: uppercase;
        }
        
        .compliance-badge.green {
            background: #d4edda;
            color: #155724;
        }
        
        .compliance-badge.yellow {
            background: #fff3cd;
            color: #856404;
        }
        
        .compliance-badge.red {
            background: #f8d7da;
            color: #721c24;
        }
        
        .clause-text {
            background: #f8f9fa;
            padding: 15px;
            border-radius: 5px;
            margin: 10px 0;
            font-style: italic;
            border-left: 3px solid #3498db;
        }
        
        .explanation {
            margin: 15px 0;
            padding: 15px;
            background: #e8f4f8;
            border-radius: 5px;
        }
        
        .recommendation {
            margin: 10px 0;
            padding: 12px;
            background: #fff9e6;
            border-left: 4px solid #f39c12;
            border-radius: 5px;
        }
        
        .alert {
            padding: 15px;
            border-radius: 5px;
            margin: 15px 0;
        }
        
        .alert.warning {
            background: #fff3cd;
            border-left: 5px solid #ffc107;
            color: #856404;
        }
        
        .alert.danger {
            background: #f8d7da;
            border-left: 5px solid #dc3545;
            color: #721c24;
        }
        
        .footer {
            margin-top: 50px;
            padding-top: 20px;
            border-top: 2px solid #ecf0f1;
            text-align: center;
            color: #7f8c8d;
            font-size: 0.9em;
        }
        
        .statute-list {
            list-style: none;
            padding: 0;
        }
        
        .statute-list li {
            padding: 10px;
            margin: 5px 0;
            background: #f8f9fa;
            border-left: 3px solid #e74c3c;
            border-radius: 3px;
        }
        
        table {
            width: 100%;
            border-collapse: collapse;
            margin: 20px 0;
        }
        
        th, td {
            padding: 12px;
            text-align: left;
            border-bottom: 1px solid #ddd;
        }
        
        th {
            background: #34495e;
            color: white;
        }
        
        tr:hover {
            background: #f5f5f5;
        }
        """
    
    def _build_header(self, report: ComplianceReport) -> str:
        """Build report header"""
        return f"""
        <div class="header">
            <h1>🔍 Legal Compliance Audit Report</h1>
            <div class="meta-info">
                <p><strong>Report ID:</strong> {report.report_id}</p>
                <p><strong>Document:</strong> {report.document_name}</p>
                <p><strong>Generated:</strong> {report.generation_timestamp.strftime('%B %d, %Y at %I:%M %p')}</p>
                <p><strong>Analysis System:</strong> AI-Powered Legal Document Analyzer for Sri Lankan Civil Law</p>
            </div>
        </div>
        """
    
    def _build_executive_summary(self, report: ComplianceReport) -> str:
        """Build executive summary section"""
        summary = report.summary
        
        return f"""
        <section class="executive-summary">
            <h2>📊 Executive Summary</h2>
            <div class="summary-grid">
                <div class="stat-card">
                    <h3>{summary.total_clauses}</h3>
                    <p>Total Clauses</p>
                </div>
                <div class="stat-card green">
                    <h3>{summary.compliant_count}</h3>
                    <p>Compliant</p>
                </div>
                <div class="stat-card yellow">
                    <h3>{summary.ambiguous_count}</h3>
                    <p>Ambiguous</p>
                </div>
                <div class="stat-card red">
                    <h3>{summary.non_compliant_count}</h3>
                    <p>Non-Compliant</p>
                </div>
            </div>
            
            <div style="margin-top: 30px;">
                <h3>Compliance Rate: {summary.compliance_rate:.1f}%</h3>
                <div style="background: #ecf0f1; height: 30px; border-radius: 15px; overflow: hidden;">
                    <div style="background: linear-gradient(to right, #2ecc71, #27ae60); 
                                width: {summary.compliance_rate}%; height: 100%; 
                                transition: width 0.5s ease;">
                    </div>
                </div>
            </div>
        </section>
        """
    
    def _build_risk_assessment(self, report: ComplianceReport) -> str:
        """Build risk assessment section"""
        risk_score = report.summary.risk_score
        risk_level = "LOW" if risk_score < 30 else "MODERATE" if risk_score < 70 else "HIGH"
        risk_color = "#2ecc71" if risk_score < 30 else "#f39c12" if risk_score < 70 else "#e74c3c"
        
        indicator_position = f"{risk_score}%"
        
        return f"""
        <section class="risk-assessment">
            <h2>⚠️ Risk Assessment</h2>
            <div class="alert {'warning' if risk_score >= 40 else 'danger' if risk_score >= 70 else ''}">
                <strong>Risk Level: {risk_level}</strong> (Score: {risk_score:.1f}/100)
            </div>
            
            <div class="risk-meter">
                <div class="risk-indicator" style="left: {indicator_position};"></div>
            </div>
            <div class="risk-labels">
                <span>Low Risk</span>
                <span>Moderate Risk</span>
                <span>High Risk</span>
            </div>
            
            <p style="margin-top: 20px;">
                This document has been analyzed against Sri Lankan statutory provisions. 
                A higher risk score indicates more potential legal issues requiring attention.
            </p>
        </section>
        """
    
    def _build_red_flags_section(self, report: ComplianceReport) -> str:
        """Build red flags section"""
        if not report.red_flags:
            return """
            <section class="red-flags">
                <h2>🚩 Critical Red Flags</h2>
                <div class="alert" style="background: #d4edda; border-left: 5px solid #28a745; color: #155724;">
                    <strong>✓ No critical violations detected.</strong>
                </div>
            </section>
            """
        
        flags_html = ""
        for i, flag in enumerate(report.red_flags, 1):
            flags_html += f"""
            <div class="clause-card red">
                <div class="clause-header">
                    <h4>Red Flag #{i}</h4>
                    <span class="compliance-badge red">Non-Compliant</span>
                </div>
                <div class="clause-text">
                    {flag.clause_text}
                </div>
                <div class="explanation">
                    <strong>Issue:</strong> {flag.explanation}
                </div>
                {f'<div class="recommendation"><strong>Recommendation:</strong> {flag.recommendation}</div>' if flag.recommendation else ''}
                {f'<p style="margin-top: 10px; font-size: 0.9em; color: #555;"><strong>Statute:</strong> {flag.matched_statute}</p>' if flag.matched_statute else ''}
            </div>
            """
        
        return f"""
        <section class="red-flags">
            <h2>🚩 Critical Red Flags</h2>
            <div class="alert danger">
                <strong>⚠️ {len(report.red_flags)} clause(s) violate Sri Lankan law and require immediate attention.</strong>
            </div>
            {flags_html}
        </section>
        """
    
    def _build_clause_analysis(self, report: ComplianceReport) -> str:
        """Build detailed clause analysis section"""
        clauses_html = ""
        
        for i, analysis in enumerate(report.clause_analyses, 1):
            compliance_class = analysis.compliance_level.value.lower().replace('_', '-')
            if 'compliant' in compliance_class and 'non' not in compliance_class:
                compliance_class = 'green'
            elif 'ambiguous' in compliance_class:
                compliance_class = 'yellow'
            else:
                compliance_class = 'red'
            
            clauses_html += f"""
            <div class="clause-card {compliance_class}">
                <div class="clause-header">
                    <h4>Clause #{i}</h4>
                    <span class="compliance-badge {compliance_class}">{analysis.compliance_level.value}</span>
                </div>
                <div class="clause-text">
                    {analysis.clause_text}
                </div>
                <div class="explanation">
                    {analysis.explanation}
                </div>
                {f'<div class="recommendation">{analysis.recommendation}</div>' if analysis.recommendation else ''}
                <p style="margin-top: 10px; font-size: 0.85em; color: #666;">
                    <strong>Confidence:</strong> {analysis.confidence_score:.1%} | 
                    <strong>NLI Label:</strong> {analysis.nli_label.value}
                    {f' | <strong>Statute:</strong> {analysis.matched_statute}' if analysis.matched_statute else ''}
                </p>
            </div>
            """
        
        return f"""
        <section class="clause-analysis">
            <h2>📋 Detailed Clause Analysis</h2>
            <p>Each clause has been analyzed against relevant Sri Lankan statutory provisions using Natural Language Inference.</p>
            {clauses_html}
        </section>
        """
    
    def _build_recommendations(self, report: ComplianceReport) -> str:
        """Build recommendations section"""
        recommendations_html = ""
        for i, rec in enumerate(report.recommendations, 1):
            recommendations_html += f"<li style='margin: 10px 0;'>{rec}</li>"
        
        violations_html = ""
        if report.statutory_violations:
            violations_html = "<h3>Statutes Violated:</h3><ul class='statute-list'>"
            for statute, clauses in report.statutory_violations.items():
                violations_html += f"""
                <li>
                    <strong>{statute}</strong>
                    <ul style="margin-top: 5px; padding-left: 20px;">
                        {''.join(f'<li style="list-style: disc;">{clause}</li>' for clause in clauses[:3])}
                    </ul>
                </li>
                """
            violations_html += "</ul>"
        
        return f"""
        <section class="recommendations">
            <h2>💡 Recommendations</h2>
            <ul style="list-style: none; padding: 0;">
                {recommendations_html}
            </ul>
            {violations_html}
        </section>
        """
    
    def _build_footer(self) -> str:
        """Build report footer"""
        return """
        <div class="footer">
            <p><strong>Disclaimer:</strong> This is an automated compliance analysis for informational purposes only.</p>
            <p>It does not constitute legal advice. Consult a qualified attorney for definitive legal guidance.</p>
            <p style="margin-top: 10px;">
                Generated by <strong>AI-Powered Legal Document Analyzer</strong> | 
                Component 4: Automated Civil Compliance Auditor
            </p>
        </div>
        """


# Singleton instance
_report_generator = None


def get_report_generator() -> ReportGenerator:
    """Get or create report generator instance"""
    global _report_generator
    if _report_generator is None:
        _report_generator = ReportGenerator()
    return _report_generator
