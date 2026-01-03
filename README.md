# Agreement Compliance Checker

**AI-Powered Legal Document Analyzer for Civil Litigation in Sri Lanka**  
**Component 4: Automated Civil Compliance Auditor & Statutory Red-Flag Detector**

## 🎯 Overview

An enterprise-level system for automated detection of illegal, unfair, or non-compliant clauses in civil agreements (employment contracts, rental agreements, consumer contracts) against Sri Lankan statutory law.

### Key Features

- 📄 **Multi-Format Document Processing**: PDF, Images (OCR), DOCX
- 🔍 **NLI-Based Compliance Detection**: Uses Natural Language Inference to compare clauses against statutory provisions
- ⚖️ **Sri Lankan Law Database**: Structured database of statutory rules from key enactments
- 🚦 **Traffic-Light Classification**: Green (compliant), Yellow (ambiguous), Red (non-compliant)
- 📊 **Professional Reports**: HTML reports with visual indicators and explanations
- 🌐 **RESTful API**: FastAPI-based enterprise architecture
- 🧪 **Production-Ready**: Comprehensive logging, error handling, testing

## 🏗️ Architecture

```
agreement-checker/
├── src/
│   ├── api.py                    # FastAPI application
│   ├── config.py                 # Configuration management
│   ├── logger.py                 # Centralized logging
│   ├── models.py                 # Pydantic data models
│   ├── database.py               # Statutory rule database
│   ├── document_processor.py    # PDF/Image/DOCX processing
│   ├── nli_engine.py            # Natural Language Inference
│   ├── compliance_service.py    # Orchestration service
│   └── report_generator.py      # HTML report generation
├── tests/
│   └── test_compliance.py       # Unit tests
├── data/
│   ├── merged_dataset.csv       # Statutory rules dataset
│   └── statutory_rules.db       # SQLite database
├── logs/                         # Application logs
├── reports/                      # Generated reports
├── uploads/                      # Uploaded documents
├── requirements.txt              # Python dependencies
├── config.yaml                   # Application configuration
├── .env.example                  # Environment variables template
└── main.py                       # Main entry point
```

## 🚀 Quick Start

### Prerequisites

- Python 3.9+
- pip
- Tesseract OCR (for image processing)
- Visual Studio (recommended IDE)

### Installation

1. **Clone or navigate to project directory**
```powershell
cd c:\aggrement\agreement-checker
```

2. **Create virtual environment**
```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
```

3. **Install dependencies**
```powershell
pip install -r requirements.txt
```

4. **Configure environment**
```powershell
Copy-Item .env.example .env
# Edit .env with your settings
```

5. **Install Tesseract OCR** (for image processing)
   - Download from: https://github.com/UB-Mannheim/tesseract/wiki
   - Install to: `C:\Program Files\Tesseract-OCR\`
   - Update `TESSERACT_PATH` in `.env`

### Running the Application

#### Option 1: API Server Mode (Recommended)

```powershell
python main.py server
```

API will be available at: `http://localhost:8000`
- Interactive docs: `http://localhost:8000/docs`
- Alternative docs: `http://localhost:8000/redoc`

#### Option 2: CLI Analysis Mode

```powershell
python main.py analyze --file "path/to/contract.pdf" --type employment
```

#### Option 3: Initialize Database Only

```powershell
python main.py init-db
```

## 📡 API Usage

### 1. Analyze Document

**Endpoint:** `POST /analyze`

**cURL Example:**
```bash
curl -X POST "http://localhost:8000/analyze" \
  -F "file=@employment_contract.pdf" \
  -F "document_type=employment"
```

**Python Example:**
```python
import requests

with open("contract.pdf", "rb") as f:
    response = requests.post(
        "http://localhost:8000/analyze",
        files={"file": f},
        data={"document_type": "employment"}
    )

report = response.json()
print(f"Compliance Rate: {report['summary']['compliance_rate']}%")
print(f"Risk Score: {report['summary']['risk_score']}")
```

**Response:**
```json
{
  "report_id": "RPT-20260103-A1B2C3",
  "document_name": "employment_contract.pdf",
  "summary": {
    "total_clauses": 25,
    "compliant_count": 18,
    "ambiguous_count": 4,
    "non_compliant_count": 3,
    "compliance_rate": 72.0,
    "risk_score": 35.0
  },
  "red_flags": [...],
  "recommendations": [...]
}
```

### 2. Retrieve Report

**Endpoint:** `GET /report/{report_id}`

```bash
curl "http://localhost:8000/report/RPT-20260103-A1B2C3" > report.html
```

### 3. Health Check

**Endpoint:** `GET /health`

```bash
curl "http://localhost:8000/health"
```

### 4. Get Statutory Rules

**Endpoint:** `GET /statutory-rules?domain=Employment&limit=100`

```bash
curl "http://localhost:8000/statutory-rules?domain=Employment"
```

## 🎨 Using with Visual Studio

### Open Project

1. Open Visual Studio 2022
2. File → Open → Folder
3. Select `c:\aggrement\agreement-checker`

### Configure Python Environment

1. View → Other Windows → Python Environments
2. Add Environment → Existing virtual environment
3. Select `venv` folder

### Run Configuration

1. Debug → Start Debugging (F5)
2. Or use Terminal: `python main.py server`

### Recommended Extensions

- Python
- Pylance
- REST Client (for API testing)

## 📊 Dataset Structure

The `merged_dataset.csv` contains:

| Column | Description |
|--------|-------------|
| Premise | Statutory provision from Sri Lankan law |
| Hypothesis | Contract clause (compliant or non-compliant example) |
| Label | ENTAILMENT (compliant) or CONTRADICTION (violates law) |

**Example:**
```csv
Premise,Hypothesis,Label
"Employees must be given at least 14 days paid annual leave","The Employee shall be entitled to 14 days paid leave per year",ENTAILMENT
"Employees must be given at least 14 days paid annual leave","No annual leave shall be granted",CONTRADICTION
```

## 🔧 Configuration

### Environment Variables (`.env`)

```ini
# API Settings
API_PORT=8000
DEBUG=True

# NLP Model
NLI_MODEL_NAME=microsoft/deberta-v3-base
USE_GPU=False

# Document Processing
MAX_FILE_SIZE_MB=50
TESSERACT_PATH=C:/Program Files/Tesseract-OCR/tesseract.exe

# Compliance Thresholds
CONTRADICTION_THRESHOLD=0.75
ENTAILMENT_THRESHOLD=0.70
```

### YAML Configuration (`config.yaml`)

Customize statutory domains, compliance levels, and processing pipelines.

## 🧪 Testing

Run unit tests:

```powershell
pytest tests/ -v
```

Run with coverage:

```powershell
pytest tests/ --cov=src --cov-report=html
```

## 📈 Workflow

1. **Upload Document**: User uploads PDF/Image/DOCX contract
2. **Document Processing**: Extract text using PyPDF2 or OCR (Tesseract)
3. **Clause Extraction**: Segment text into individual clauses
4. **Domain Classification**: Identify legal domain (Employment, Rental, etc.)
5. **Statutory Matching**: Retrieve relevant statutory rules from database
6. **NLI Analysis**: Compare each clause against statutes using transformer model
7. **Compliance Classification**: 
   - Green: Clause complies with law (ENTAILMENT)
   - Yellow: Ambiguous, requires review (NEUTRAL)
   - Red: Violates law (CONTRADICTION)
8. **Report Generation**: Create professional HTML report with:
   - Executive summary
   - Risk assessment
   - Red flags
   - Clause-by-clause analysis
   - Recommendations

## 🎯 Use Cases

1. **Pre-Litigation Review**: Identify unlawful clauses before disputes arise
2. **Contract Vetting**: Citizens review employment/rental agreements
3. **Legal Practice**: Lawyers use for preliminary compliance audits
4. **Research**: Analyze patterns in contract compliance
5. **Consumer Protection**: Detect unfair terms in consumer agreements

## 🔐 Security & Privacy

- No data is stored permanently without consent
- Uploaded files are processed in memory when possible
- Reports contain no personal identification
- Suitable for sensitive legal documents

## ⚠️ Limitations & Disclaimers

1. **Not Legal Advice**: This is an automated analysis tool, not a substitute for qualified legal counsel
2. **Sri Lankan Law Focus**: Trained on Sri Lankan statutes; not applicable to other jurisdictions
3. **Model Accuracy**: NLI models may have false positives/negatives
4. **Manual Review Required**: All red flags should be reviewed by legal professionals
5. **Dataset Coverage**: Limited to statutes in training dataset

## 🚀 Future Enhancements

- [ ] Fine-tuned Legal-BERT model on Sri Lankan case law
- [ ] Multi-language support (Sinhala, Tamil)
- [ ] Integration with case law database
- [ ] Real-time collaboration features
- [ ] Mobile application
- [ ] Blockchain-based audit trail

## 📚 References

### Sri Lankan Legislation Covered

- Shop and Office Employees Act
- Industrial Disputes Act
- Maternity Benefits Ordinance
- Rent Act
- Gratuity Act
- Employees' Provident Fund Act
- Employees' Trust Fund Act
- National Minimum Wage of Workers Act
- Consumer Affairs Authority Act

## 🤝 Contributing

This is an academic/research project. For contributions:

1. Fork the repository
2. Create feature branch
3. Add tests for new features
4. Submit pull request

## 📞 Support

For issues or questions:
- Check `/docs` endpoint for API documentation
- Review logs in `logs/` directory
- Enable DEBUG mode for detailed error messages

## 📄 License

This project is for educational and research purposes.

---

**Developed as Component 4 of AI-Powered Legal Document Analyzer for Civil Litigation in Sri Lanka**

*Advancing access to justice through AI and legal technology*
