# System Architecture

## Component 4: Automated Civil Compliance Auditor & Statutory Red-Flag Detector

### High-Level Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                        USER INTERFACE                           │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────────────┐  │
│  │  Web API     │  │  CLI Tool    │  │  Python SDK          │  │
│  │ (FastAPI)    │  │              │  │                      │  │
│  └──────┬───────┘  └──────┬───────┘  └──────┬───────────────┘  │
└─────────┼──────────────────┼──────────────────┼──────────────────┘
          │                  │                  │
          └──────────────────┼──────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────────┐
│                    API LAYER (FastAPI)                          │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │  Endpoints: /analyze, /report, /statutory-rules, /health │  │
│  └──────────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────────┐
│              ORCHESTRATION LAYER (Services)                     │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │              Compliance Service                           │  │
│  │  • Workflow coordination                                  │  │
│  │  • Domain classification                                  │  │
│  │  • Report aggregation                                     │  │
│  └──────────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────────┘
                             │
          ┌──────────────────┼──────────────────┐
          ▼                  ▼                  ▼
┌─────────────────┐  ┌──────────────┐  ┌───────────────────┐
│   DOCUMENT      │  │  NLI ENGINE  │  │  REPORT           │
│   PROCESSOR     │  │              │  │  GENERATOR        │
│                 │  │  • DeBERTa   │  │                   │
│  • PDF Extract  │  │  • Sentence  │  │  • HTML Reports   │
│  • OCR (Tess.)  │  │    Trans.    │  │  • Visualizations │
│  • DOCX Parse   │  │  • Fallback  │  │  • Exports        │
│  • Clause Split │  │    Logic     │  │                   │
└────────┬────────┘  └──────┬───────┘  └───────────────────┘
         │                  │
         └──────────────────┼───────────┐
                            │           │
                            ▼           ▼
                   ┌─────────────────────────┐
                   │   DATA ACCESS LAYER     │
                   │                         │
                   │  ┌──────────────────┐   │
                   │  │ Statutory Rules  │   │
                   │  │ Database (SQLite)│   │
                   │  │                  │   │
                   │  │ • Premises       │   │
                   │  │ • Statutes       │   │
                   │  │ • Domains        │   │
                   │  └──────────────────┘   │
                   └─────────────────────────┘
                            │
                            ▼
                   ┌─────────────────────────┐
                   │   LOGGING & CONFIG      │
                   │                         │
                   │  • Loguru              │
                   │  • Pydantic Config     │
                   │  • YAML Settings       │
                   └─────────────────────────┘
```

### Data Flow

```
1. UPLOAD
   User uploads PDF/Image/DOCX
          ↓
2. VALIDATION
   Check file size, format
          ↓
3. TEXT EXTRACTION
   • PDF: PyPDF2 → OCR fallback
   • Image: Tesseract OCR
   • DOCX: python-docx
          ↓
4. CLAUSE SEGMENTATION
   Split text by patterns:
   • Numbered clauses (1., 2.)
   • Section headers
   • Paragraph breaks
          ↓
5. DOMAIN CLASSIFICATION
   Keyword matching → Legal domain
   (Employment, Rental, Consumer)
          ↓
6. STATUTORY RETRIEVAL
   Query DB for relevant statutes
   Filter by domain
          ↓
7. NLI INFERENCE
   For each clause × statute pair:
   • Tokenize (premise, hypothesis)
   • Model inference
   • Get label + confidence
          ↓
8. COMPLIANCE MAPPING
   Map NLI labels to compliance:
   • ENTAILMENT → GREEN (compliant)
   • CONTRADICTION → RED (violates)
   • NEUTRAL → YELLOW (ambiguous)
          ↓
9. REPORT GENERATION
   • Calculate summary stats
   • Identify red flags
   • Generate recommendations
   • Create HTML report
          ↓
10. RESPONSE
    Return JSON + save HTML
```

### Module Breakdown

#### 1. API Layer (`api.py`)
- **Responsibility**: HTTP endpoints, request/response handling
- **Framework**: FastAPI
- **Features**: 
  - Async request handling
  - File upload validation
  - CORS support
  - Interactive documentation

#### 2. Compliance Service (`compliance_service.py`)
- **Responsibility**: Main workflow orchestration
- **Functions**:
  - `process_document()`: Main entry point
  - `_infer_domain()`: Domain classification
  - `_generate_report()`: Report creation
- **Dependencies**: Document Processor, NLI Engine, Database

#### 3. Document Processor (`document_processor.py`)
- **Responsibility**: Document parsing and clause extraction
- **Supported Formats**: PDF, PNG, JPG, JPEG, DOCX
- **Key Methods**:
  - `process_document()`: Main processing
  - `_extract_from_pdf()`: PDF text extraction
  - `_ocr_pdf()`: OCR for scanned PDFs
  - `_extract_clauses()`: Regex-based segmentation

#### 4. NLI Engine (`nli_engine.py`)
- **Responsibility**: Natural Language Inference
- **Model**: microsoft/deberta-v3-base (default)
- **Process**:
  1. Tokenize (premise, hypothesis)
  2. Model forward pass
  3. Softmax → probabilities
  4. Map to compliance level
- **Fallback**: Keyword-based matching

#### 5. Statutory Database (`database.py`)
- **Responsibility**: Storage and retrieval of legal rules
- **Storage**: SQLite
- **Schema**:
  ```sql
  CREATE TABLE statutory_rules (
    id INTEGER PRIMARY KEY,
    premise TEXT NOT NULL,
    statute_name TEXT,
    domain TEXT,
    category TEXT,
    created_at TIMESTAMP
  )
  ```
- **Features**: Domain filtering, keyword search, CSV import

#### 6. Report Generator (`report_generator.py`)
- **Responsibility**: HTML report creation
- **Output**: Professional HTML with:
  - Executive summary
  - Risk meter
  - Traffic-light clause cards
  - Recommendations
  - Statutory violations
- **Styling**: Embedded CSS, responsive design

### Configuration Management

```python
# Hierarchical Configuration
.env (environment variables)
  ↓
config.yaml (structured settings)
  ↓
Pydantic Models (validated config)
  ↓
Application Code
```

**Key Configs**:
- API settings (host, port, workers)
- NLP model settings (model name, GPU usage)
- Document processing (max size, formats, OCR)
- Compliance thresholds (contradiction, entailment)

### Security Considerations

1. **File Upload**: Size limits, format validation
2. **Input Sanitization**: Filename cleaning, SQL injection prevention
3. **Resource Limits**: Processing timeouts, memory limits
4. **Logging**: No sensitive data in logs
5. **Error Handling**: Generic error messages to clients

### Scalability

**Current (Single-Server)**:
- In-process NLI inference
- SQLite database
- File-based reports

**Future (Distributed)**:
- Model serving (TensorFlow Serving / TorchServe)
- PostgreSQL database with connection pooling
- Cloud storage (S3) for reports
- Message queue (Celery) for async processing
- Kubernetes deployment

### Performance Metrics

| Operation | Avg. Time | Notes |
|-----------|-----------|-------|
| PDF Extract (10 pages) | ~2s | Text-based |
| OCR Processing (10 pages) | ~15s | Image-based |
| Clause Extraction | <1s | Regex |
| NLI Inference (per clause) | ~100ms | CPU |
| Report Generation | ~1s | HTML |
| **Total (10-page contract)** | ~10-30s | End-to-end |

### Error Handling Strategy

```python
Try:
    Process document
Except FileError:
    Return 400 "Invalid file"
Except ModelError:
    Log error, use fallback NLI
    Return partial results
Except DatabaseError:
    Log error
    Return 500 "Database unavailable"
Finally:
    Cleanup temp files
    Log completion
```

### Deployment Options

#### Option 1: Local Development
```bash
python main.py server
```

#### Option 2: Production (Uvicorn)
```bash
uvicorn src.api:app --host 0.0.0.0 --port 8000 --workers 4
```

#### Option 3: Docker
```dockerfile
FROM python:3.9
WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt
COPY . .
CMD ["python", "main.py", "server"]
```

#### Option 4: Cloud (Azure/AWS)
- Azure App Service
- AWS Elastic Beanstalk
- Google Cloud Run

### Testing Strategy

1. **Unit Tests**: Individual module testing
2. **Integration Tests**: End-to-end workflows
3. **Load Tests**: Concurrent requests handling
4. **Validation Tests**: Legal accuracy testing

### Monitoring & Observability

**Logs**:
- Application logs → `logs/app.log`
- Error logs → `logs/errors.log`
- Rotation: 10 MB per file
- Retention: 30 days

**Metrics** (Future):
- Request count
- Response times
- Error rates
- Model accuracy

**Alerts** (Future):
- High error rate
- Slow response times
- Disk space low

---

**Architecture Version**: 1.0  
**Last Updated**: January 3, 2026  
**Status**: Production-Ready
