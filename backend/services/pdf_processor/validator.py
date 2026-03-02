"""
PDF Validator — validates uploaded PDF files.
"""
import os


class PDFValidationError(Exception):
    """Raised when PDF validation fails."""
    pass


def validate_pdf(file_path, max_size_mb=50):
    """
    Validate a PDF file for format, size, and basic integrity.

    Args:
        file_path: Path to the PDF file
        max_size_mb: Maximum allowed file size in MB

    Returns:
        dict with validation result

    Raises:
        PDFValidationError if validation fails
    """
    # Check file exists
    if not os.path.exists(file_path):
        raise PDFValidationError("File not found.")

    # Check extension
    if not file_path.lower().endswith('.pdf'):
        raise PDFValidationError("File is not a PDF. Only .pdf files are accepted.")

    # Check file size
    file_size = os.path.getsize(file_path)
    max_size_bytes = max_size_mb * 1024 * 1024
    if file_size > max_size_bytes:
        raise PDFValidationError(f"File size ({file_size / (1024*1024):.1f}MB) exceeds maximum allowed ({max_size_mb}MB).")

    if file_size == 0:
        raise PDFValidationError("File is empty.")

    # Check PDF header (magic bytes)
    with open(file_path, 'rb') as f:
        header = f.read(5)
        if header != b'%PDF-':
            raise PDFValidationError("File does not have a valid PDF header. It may be corrupted.")

    # Try opening with PyMuPDF for deeper validation
    try:
        import fitz
        doc = fitz.open(file_path)
        page_count = len(doc)
        if page_count == 0:
            doc.close()
            raise PDFValidationError("PDF has no pages.")
        doc.close()
    except PDFValidationError:
        raise
    except Exception as e:
        raise PDFValidationError(f"PDF is corrupted or cannot be read: {str(e)}")

    return {
        'valid': True,
        'file_size_mb': round(file_size / (1024 * 1024), 2),
        'page_count': page_count,
    }
