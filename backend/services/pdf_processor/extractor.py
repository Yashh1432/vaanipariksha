"""
PDF Text Extractor — extracts text from PDF using PyMuPDF with optional OCR fallback.
"""
import fitz  # PyMuPDF


def extract_text_from_pdf(file_path):
    """
    Extract text from a PDF file page by page.

    Uses PyMuPDF (fitz) for text extraction. Falls back to OCR via
    Tesseract if a page yields no text (scanned PDF).

    Args:
        file_path: Path to the PDF file

    Returns:
        list of dicts: [{'page': int, 'text': str, 'method': str}, ...]
    """
    doc = fitz.open(file_path)
    pages = []

    for page_num in range(len(doc)):
        page = doc[page_num]

        # Try direct text extraction first
        text = page.get_text("text").strip()

        if text and len(text) > 20:
            pages.append({
                'page': page_num + 1,
                'text': text,
                'method': 'text_extraction'
            })
        else:
            # Fallback: try OCR
            ocr_text = _try_ocr(page)
            if ocr_text:
                pages.append({
                    'page': page_num + 1,
                    'text': ocr_text,
                    'method': 'ocr'
                })
            else:
                pages.append({
                    'page': page_num + 1,
                    'text': text if text else '',
                    'method': 'empty'
                })

    doc.close()
    return pages


def _try_ocr(page):
    """
    Attempt OCR on a PDF page using Tesseract.

    Args:
        page: PyMuPDF page object

    Returns:
        str: Extracted text or empty string if OCR fails/unavailable
    """
    try:
        import pytesseract
        from PIL import Image
        import io

        # Render page to image at 200 DPI
        pix = page.get_pixmap(dpi=200)
        img_bytes = pix.tobytes("png")
        img = Image.open(io.BytesIO(img_bytes))

        # Run OCR
        text = pytesseract.image_to_string(img).strip()
        return text if len(text) > 10 else ''
    except ImportError:
        # Tesseract not installed — skip OCR
        return ''
    except Exception:
        return ''
