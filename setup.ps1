"""
PowerShell Setup Script
Automates project setup on Windows
"""

# Run this script with: .\setup.ps1

Write-Host "=================================" -ForegroundColor Cyan
Write-Host "Agreement Compliance Checker Setup" -ForegroundColor Cyan
Write-Host "=================================" -ForegroundColor Cyan
Write-Host ""

# Check Python installation
Write-Host "Checking Python installation..." -ForegroundColor Yellow
$pythonVersion = python --version 2>&1
if ($LASTEXITCODE -eq 0) {
    Write-Host "✓ Python found: $pythonVersion" -ForegroundColor Green
} else {
    Write-Host "✗ Python not found. Please install Python 3.9+ first." -ForegroundColor Red
    exit 1
}

# Create virtual environment
Write-Host ""
Write-Host "Creating virtual environment..." -ForegroundColor Yellow
if (Test-Path "venv") {
    Write-Host "✓ Virtual environment already exists" -ForegroundColor Green
} else {
    python -m venv venv
    Write-Host "✓ Virtual environment created" -ForegroundColor Green
}

# Activate virtual environment
Write-Host ""
Write-Host "Activating virtual environment..." -ForegroundColor Yellow
& ".\venv\Scripts\Activate.ps1"

# Install dependencies
Write-Host ""
Write-Host "Installing dependencies..." -ForegroundColor Yellow
pip install -r requirements.txt
Write-Host "✓ Dependencies installed" -ForegroundColor Green

# Create necessary directories
Write-Host ""
Write-Host "Creating directories..." -ForegroundColor Yellow
$directories = @("data", "logs", "reports", "uploads", "examples")
foreach ($dir in $directories) {
    if (-not (Test-Path $dir)) {
        New-Item -ItemType Directory -Path $dir | Out-Null
        Write-Host "✓ Created $dir/" -ForegroundColor Green
    } else {
        Write-Host "✓ $dir/ exists" -ForegroundColor Green
    }
}

# Copy environment file
Write-Host ""
Write-Host "Setting up environment..." -ForegroundColor Yellow
if (-not (Test-Path ".env")) {
    Copy-Item ".env.example" ".env"
    Write-Host "✓ Created .env file (please configure it)" -ForegroundColor Green
} else {
    Write-Host "✓ .env file exists" -ForegroundColor Green
}

# Check Tesseract
Write-Host ""
Write-Host "Checking Tesseract OCR..." -ForegroundColor Yellow
$tesseractPath = "C:\Program Files\Tesseract-OCR\tesseract.exe"
if (Test-Path $tesseractPath) {
    Write-Host "✓ Tesseract OCR found" -ForegroundColor Green
} else {
    Write-Host "⚠ Tesseract OCR not found at default location" -ForegroundColor Yellow
    Write-Host "  Download from: https://github.com/UB-Mannheim/tesseract/wiki" -ForegroundColor Yellow
    Write-Host "  Update TESSERACT_PATH in .env file" -ForegroundColor Yellow
}

# Initialize database
Write-Host ""
Write-Host "Initializing statutory rules database..." -ForegroundColor Yellow
python main.py init-db
if ($LASTEXITCODE -eq 0) {
    Write-Host "✓ Database initialized" -ForegroundColor Green
} else {
    Write-Host "⚠ Database initialization failed (dataset may be missing)" -ForegroundColor Yellow
}

# Final message
Write-Host ""
Write-Host "=================================" -ForegroundColor Cyan
Write-Host "Setup Complete!" -ForegroundColor Green
Write-Host "=================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "Next steps:" -ForegroundColor Yellow
Write-Host "1. Review and configure .env file" -ForegroundColor White
Write-Host "2. Ensure merged_dataset.csv is in project root or data/ folder" -ForegroundColor White
Write-Host "3. Start the API server:" -ForegroundColor White
Write-Host "   python main.py server" -ForegroundColor Cyan
Write-Host ""
Write-Host "Or analyze a document directly:" -ForegroundColor White
Write-Host "   python main.py analyze --file contract.pdf --type employment" -ForegroundColor Cyan
Write-Host ""
Write-Host "API Documentation will be at: http://localhost:8000/docs" -ForegroundColor White
Write-Host ""
