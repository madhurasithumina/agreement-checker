"""
Document Processing Module
Handles PDF/Image upload, OCR, and clause extraction
"""

import io
import re
from pathlib import Path
from typing import List, Optional, Tuple, BinaryIO
from PIL import Image
import PyPDF2
import pytesseract
from pdf2image import convert_from_bytes
import docx

from src.models import ContractClause
from src.config import config, yaml_config
from src.logger import get_logger

logger = get_logger()


class DocumentProcessor:
    """Processes uploaded documents and extracts clauses"""
    
    def __init__(self):
        """Initialize document processor"""
        self.tesseract_cmd = config.document_processing.tesseract_path
        if self.tesseract_cmd:
            pytesseract.pytesseract.tesseract_cmd = self.tesseract_cmd
        
        self.config = yaml_config.get('document_processing', {})
        self.clause_config = self.config.get('clause_extraction', {})
    
    def process_document(self, file_content: bytes, filename: str, file_type: str) -> Tuple[str, List[ContractClause]]:
        """
        Process uploaded document and extract text and clauses
        
        Args:
            file_content: Binary file content
            filename: Original filename
            file_type: File extension (pdf, png, jpg, docx)
            
        Returns:
            Tuple of (full_text, list_of_clauses)
        """
        logger.info(f"Processing document: {filename} ({file_type})")
        
        try:
            # Extract text based on file type
            if file_type.lower() == 'pdf':
                text = self._extract_from_pdf(file_content)
            elif file_type.lower() in ['png', 'jpg', 'jpeg']:
                text = self._extract_from_image(file_content)
            elif file_type.lower() == 'docx':
                text = self._extract_from_docx(file_content)
            else:
                raise ValueError(f"Unsupported file type: {file_type}")
            
            # Extract clauses from text
            clauses = self._extract_clauses(text)
            
            logger.info(f"Extracted {len(clauses)} clauses from {filename}")
            return text, clauses
            
        except Exception as e:
            logger.error(f"Error processing document {filename}: {e}")
            raise
    
    def _extract_from_pdf(self, pdf_content: bytes) -> str:
        """Extract text from PDF using PyPDF2 and OCR fallback"""
        try:
            # Try text extraction first
            pdf_file = io.BytesIO(pdf_content)
            pdf_reader = PyPDF2.PdfReader(pdf_file)
            
            text = ""
            for page_num, page in enumerate(pdf_reader.pages):
                page_text = page.extract_text()
                if page_text and page_text.strip():
                    text += f"\n[Page {page_num + 1}]\n{page_text}"
            
            # If little text extracted, use OCR
            if len(text.strip()) < 100:
                logger.info("Falling back to OCR for PDF")
                text = self._ocr_pdf(pdf_content)
            
            return text.strip()
            
        except Exception as e:
            logger.error(f"Error extracting text from PDF: {e}")
            # Fallback to OCR
            return self._ocr_pdf(pdf_content)
    
    def _ocr_pdf(self, pdf_content: bytes) -> str:
        """Perform OCR on PDF pages"""
        try:
            # Convert PDF to images
            images = convert_from_bytes(
                pdf_content,
                dpi=config.document_processing.ocr_dpi
            )
            
            text = ""
            for page_num, image in enumerate(images):
                page_text = pytesseract.image_to_string(
                    image,
                    lang=config.document_processing.ocr_language
                )
                text += f"\n[Page {page_num + 1}]\n{page_text}"
            
            return text.strip()
            
        except Exception as e:
            logger.error(f"OCR failed: {e}")
            raise
    
    def _extract_from_image(self, image_content: bytes) -> str:
        """Extract text from image using OCR"""
        try:
            image = Image.open(io.BytesIO(image_content))
            
            # Preprocess image if needed
            image = self._preprocess_image(image)
            
            # Perform OCR
            text = pytesseract.image_to_string(
                image,
                lang=config.document_processing.ocr_language
            )
            
            return text.strip()
            
        except Exception as e:
            logger.error(f"Error extracting text from image: {e}")
            raise
    
    def _preprocess_image(self, image: Image.Image) -> Image.Image:
        """Preprocess image for better OCR results"""
        try:
            # Convert to grayscale
            image = image.convert('L')
            
            # Additional preprocessing can be added here
            # (e.g., binarization, noise reduction, deskewing)
            
            return image
        except Exception as e:
            logger.warning(f"Image preprocessing failed: {e}")
            return image
    
    def _extract_from_docx(self, docx_content: bytes) -> str:
        """Extract text from DOCX file"""
        try:
            doc = docx.Document(io.BytesIO(docx_content))
            
            text = ""
            for para in doc.paragraphs:
                text += para.text + "\n"
            
            return text.strip()
            
        except Exception as e:
            logger.error(f"Error extracting text from DOCX: {e}")
            raise
    
    def _extract_clauses(self, text: str) -> List[ContractClause]:
        """
        Extract individual clauses from contract text
        
        Args:
            text: Full contract text
            
        Returns:
            List of ContractClause objects
        """
        clauses = []
        
        # Get split patterns from config
        split_patterns = self.clause_config.get('split_patterns', [
            r'\n\n+',  # Double newlines
            r'\d+\.\s+',  # Numbered clauses (1. 2. etc.)
            r'\([a-z]\)',  # Lettered sub-clauses (a) (b) etc.)
            r'Article\s+\d+',
            r'Clause\s+\d+',
            r'Section\s+\d+'
        ])
        
        # Combine patterns
        combined_pattern = '|'.join(f'({pattern})' for pattern in split_patterns)
        
        # Split text into segments
        segments = re.split(combined_pattern, text)
        segments = [seg.strip() for seg in segments if seg and seg.strip()]
        
        # Filter by length
        min_length = self.clause_config.get('min_length', 20)
        max_length = self.clause_config.get('max_length', 1000)
        
        position_index = 0
        for segment in segments:
            if min_length <= len(segment) <= max_length:
                # Extract clause number if present
                clause_number = self._extract_clause_number(segment)
                
                clause = ContractClause(
                    text=segment,
                    clause_number=clause_number,
                    position_index=position_index
                )
                clauses.append(clause)
                position_index += 1
        
        # If no clauses found, treat entire text as single clause
        if not clauses and len(text) >= min_length:
            clauses.append(ContractClause(
                text=text[:max_length],
                position_index=0
            ))
        
        return clauses
    
    def _extract_clause_number(self, text: str) -> Optional[str]:
        """Extract clause number from text"""
        # Try to find numbered patterns at start
        patterns = [
            r'^(\d+\.?\d*)',  # 1, 1.1, 1.2.3
            r'^Article\s+(\d+)',
            r'^Clause\s+(\d+)',
            r'^Section\s+(\d+)',
            r'^\(([a-z])\)'  # (a), (b)
        ]
        
        for pattern in patterns:
            match = re.search(pattern, text.strip(), re.IGNORECASE)
            if match:
                return match.group(1)
        
        return None
    
    def validate_file(self, filename: str, file_size: int) -> Tuple[bool, str]:
        """
        Validate uploaded file
        
        Args:
            filename: Name of file
            file_size: Size in bytes
            
        Returns:
            Tuple of (is_valid, error_message)
        """
        # Check file size
        max_size = config.document_processing.max_file_size_mb * 1024 * 1024
        if file_size > max_size:
            return False, f"File size exceeds maximum of {config.document_processing.max_file_size_mb}MB"
        
        # Check file extension
        file_ext = filename.split('.')[-1].lower()
        if file_ext not in config.document_processing.supported_formats:
            return False, f"File format '{file_ext}' not supported. Allowed: {', '.join(config.document_processing.supported_formats)}"
        
        return True, ""


# Singleton instance
_processor_instance: Optional[DocumentProcessor] = None


def get_document_processor() -> DocumentProcessor:
    """Get or create document processor instance"""
    global _processor_instance
    if _processor_instance is None:
        _processor_instance = DocumentProcessor()
    return _processor_instance
