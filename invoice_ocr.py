#!/usr/bin/env python3
"""
Invoice OCR to CSV - Data extraction from PDF/JPG invoices
Uses Tesseract OCR (free, on-premise)
"""
import os
import re
import sys
import argparse
from pathlib import Path
from typing import List, Optional, Tuple
from dataclasses import dataclass, asdict

import pandas as pd
import numpy as np
from PIL import Image
import pytesseract
import cv2

# PDF support - PyMuPDF (preferred, doesn't require Poppler)
try:
    import fitz  # PyMuPDF
except ImportError:
    fitz = None

# PDF support - pdf2image (requires Poppler)
try:
    from pdf2image import convert_from_path
except ImportError:
    convert_from_path = None

# --- CONFIGURATION ---
TESSERACT_LANG = "pol+eng"
SUPPORTED_EXTENSIONS = {".pdf", ".png", ".jpg", ".jpeg", ".tif", ".tiff"}
DEFAULT_DPI = 300

# Windows: Tesseract path (change if installed in different location)
TESSERACT_PATHS = [
    r"C:\Program Files\Tesseract-OCR\tesseract.exe",
    r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe",
    "tesseract",  # Fallback to PATH
]


@dataclass
class InvoiceData:
    """Data extracted from invoice"""
    file_name: str
    page: str  # Can be "1" or "1-3" for multi-page documents
    invoice_no: Optional[str] = None
    issue_date: Optional[str] = None
    sale_date: Optional[str] = None
    seller_name: Optional[str] = None
    seller_nip: Optional[str] = None
    buyer_name: Optional[str] = None
    buyer_nip: Optional[str] = None
    bank_account: Optional[str] = None
    currency: Optional[str] = "PLN"
    total_net: Optional[str] = None
    total_vat: Optional[str] = None
    total_gross: Optional[str] = None
    amount_validation: Optional[str] = None
    raw_confidence: Optional[float] = None


# --- TESSERACT INITIALIZATION ---
def setup_tesseract():
    """Find and configure Tesseract path"""
    for path in TESSERACT_PATHS:
        if os.path.exists(path) or path == "tesseract":
            pytesseract.pytesseract.tesseract_cmd = path
            try:
                # Test if it works
                pytesseract.get_tesseract_version()
                print(f"[INFO] Tesseract found: {path}")
                return True
            except Exception:
                continue
    
    print("[ERROR] Tesseract OCR not found!")
    print("Install Tesseract from: https://github.com/UB-Mannheim/tesseract/wiki")
    print("Make sure to select your language during installation.")
    return False


# --- IMAGE PREPROCESSING ---
def preprocess_image(img: Image.Image, enhance: bool = True) -> Image.Image:
    """
    Image preprocessing for better OCR
    - Grayscale conversion
    - Adaptive threshold
    - Denoising
    """
    if not enhance:
        return img.convert('L')
    
    # Convert PIL -> OpenCV
    img_array = np.array(img)
    if len(img_array.shape) == 3:
        gray = cv2.cvtColor(img_array, cv2.COLOR_RGB2GRAY)
    else:
        gray = img_array
    
    # Denoising
    denoised = cv2.fastNlMeansDenoising(gray, None, h=10, templateWindowSize=7, searchWindowSize=21)
    
    # Adaptive threshold dla lepszego kontrastu
    binary = cv2.adaptiveThreshold(
        denoised, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY, 31, 10
    )
    
    return Image.fromarray(binary)


# --- PDF -> IMAGES ---
def pdf_to_images(pdf_path: str, dpi: int = DEFAULT_DPI) -> List[Image.Image]:
    """Converts PDF to list of images (one per page)"""
    
    # METHOD 1: PyMuPDF (recommended - doesn't require Poppler!)
    if fitz is not None:
        try:
            doc = fitz.open(pdf_path)
            images = []
            
            # Convert each page to image
            for page_num in range(len(doc)):
                page = doc[page_num]
                # Calculate matrix for requested DPI (default 72 DPI in PDF)
                zoom = dpi / 72.0
                mat = fitz.Matrix(zoom, zoom)
                pix = page.get_pixmap(matrix=mat)
                
                # Convert to PIL Image
                img_data = pix.tobytes("png")
                from io import BytesIO
                img = Image.open(BytesIO(img_data))
                images.append(img)
            
            doc.close()
            print(f"[INFO] PDF rendered by PyMuPDF ({dpi} DPI)")
            return images
            
        except Exception as e:
            print(f"[WARN] PyMuPDF error: {e}")
    
    # METHOD 2: pdf2image + Poppler (fallback)
    if convert_from_path is not None:
        try:
            images = convert_from_path(pdf_path, dpi=dpi)
            print(f"[INFO] PDF rendered by pdf2image ({dpi} DPI)")
            return images
        except Exception as e:
            print(f"[WARN] pdf2image error: {e}")
    
    # If no method works
    raise RuntimeError(
        "Cannot process PDF. Install one of the options:\n"
        "  PyMuPDF (RECOMMENDED - no Poppler needed): pip install pymupdf\n"
        "  pdf2image (requires Poppler): pip install pdf2image + install Poppler\n"
        "\n"
        "PyMuPDF is recommended as it works without external dependencies!"
    )


# --- OCR ---
def ocr_image(img: Image.Image, lang: str = TESSERACT_LANG) -> Tuple[str, float]:
    """
    Performs OCR on image
    Returns: (text, average confidence 0-100)
    """
    config = "--psm 6"  # Assume uniform block of text
    
    try:
        # OCR z danymi o pewności
        data = pytesseract.image_to_data(img, lang=lang, config=config, output_type=pytesseract.Output.DICT)
        
        # Wyciągnij tekst
        text = pytesseract.image_to_string(img, lang=lang, config=config)
        
        # Oblicz średnią pewność (confidence)
        confidences = [int(c) for c in data['conf'] if c != '-1']
        avg_confidence = sum(confidences) / len(confidences) if confidences else 0.0
        
        return text, avg_confidence
        
    except pytesseract.TesseractNotFoundError:
        raise RuntimeError("Tesseract not properly installed or configured")
    except Exception as e:
        print(f"[WARN] OCR error: {e}")
        return "", 0.0


# --- INVOICE DATA PARSING ---

# Wzorce regex
DATE_PATTERN = re.compile(
    r'(\d{4}[-./]\d{2}[-./]\d{2})|(\d{2}[-./]\d{2}[-./]\d{4})',
    re.IGNORECASE
)

INVOICE_NO_PATTERN = re.compile(
    r'(?:Faktura\s+(?:VAT\s+)?(?:nr\.?|numer)?|Nr\.?\s+faktury|Invoice\s+(?:No\.?)?)\s*:?\s*([A-Z0-9/\-]+)',
    re.IGNORECASE
)

NIP_PATTERN = re.compile(
    r'NIP\s*:?\s*([0-9\-\s]{10,15})',
    re.IGNORECASE
)

CURRENCY_PATTERN = re.compile(
    r'\b(PLN|EUR|USD|GBP|CHF)\b',
    re.IGNORECASE
)

# Amount pattern: 1 234,56 or 1234.56 or 1,234.56
AMOUNT_PATTERN = re.compile(
    r'(\d{1,3}(?:[\s\u00A0]?\d{3})*[,.]?\d{2})',
    re.IGNORECASE
)

# Bank account pattern (IBAN or Polish format)
BANK_ACCOUNT_PATTERN = re.compile(
    r'(?:(?:Rachunek|Konto|Bank\s*account|IBAN)\s*:?\s*)?([A-Z]{2}\s*\d{2}(?:\s*\d{4}){6}\s*\d{4}|\d{2}(?:\s*\d{4}){6})',
    re.IGNORECASE
)


def normalize_nip(nip: str) -> str:
    """Normalizes tax ID: removes spaces, hyphens"""
    return re.sub(r'[\s\-]', '', nip)


def normalize_date(date_str: str) -> str:
    """Normalizes date to YYYY-MM-DD format"""
    date_str = date_str.strip()
    
    # YYYY-MM-DD lub YYYY.MM.DD lub YYYY/MM/DD
    if re.match(r'\d{4}[-./]\d{2}[-./]\d{2}', date_str):
        return date_str.replace('/', '-').replace('.', '-')
    
    # DD-MM-YYYY lub DD.MM.YYYY lub DD/MM/YYYY
    if re.match(r'\d{2}[-./]\d{2}[-./]\d{4}', date_str):
        parts = re.split(r'[-./]', date_str)
        return f"{parts[2]}-{parts[1]}-{parts[0]}"
    
    return date_str


def normalize_amount(amount: str) -> str:
    """Normalizes amount to format with decimal point"""
    # Remove spaces and NBSP
    amount = amount.replace('\u00A0', '').replace(' ', '')
    
    # If both comma and dot, comma is thousands separator
    if ',' in amount and '.' in amount:
        amount = amount.replace(',', '')
    # If only comma, it's decimal separator
    elif ',' in amount:
        amount = amount.replace(',', '.')
    
    try:
        return f"{float(amount):.2f}"
    except ValueError:
        return amount


def extract_invoice_number(text: str) -> Optional[str]:
    """Extracts invoice number"""
    match = INVOICE_NO_PATTERN.search(text)
    if match:
        return match.group(1).strip()
    return None


def extract_dates(text: str) -> Tuple[Optional[str], Optional[str]]:
    """
    Extracts dates: issue date, sale date
    Heuristic: first date = issue, second = sale
    """
    dates = []
    for match in DATE_PATTERN.finditer(text):
        date_str = match.group(1) or match.group(2)
        normalized = normalize_date(date_str)
        if normalized not in dates:
            dates.append(normalized)
    
    issue_date = dates[0] if len(dates) > 0 else None
    sale_date = dates[1] if len(dates) > 1 else None
    
    return issue_date, sale_date


def extract_nips(text: str) -> Tuple[Optional[str], Optional[str]]:
    """
    Extracts tax IDs: seller and buyer
    Heuristic: first ID = seller, second = buyer
    """
    nips = []
    for match in NIP_PATTERN.finditer(text):
        nip = normalize_nip(match.group(1))
        if nip and nip not in nips:
            nips.append(nip)
    
    seller_nip = nips[0] if len(nips) > 0 else None
    buyer_nip = nips[1] if len(nips) > 1 else None
    
    return seller_nip, buyer_nip


def extract_currency(text: str) -> str:
    """Extracts currency (default PLN)"""
    match = CURRENCY_PATTERN.search(text)
    return match.group(1).upper() if match else "PLN"


def extract_amounts(text: str) -> Tuple[Optional[str], Optional[str], Optional[str]]:
    """
    Extracts amounts: net, VAT, gross
    Heuristic: looks for lines with labels "net", "vat", "gross"
    """
    lines = text.split('\n')
    
    total_net = None
    total_vat = None
    total_gross = None
    
    # Search in lines
    for i, line in enumerate(lines):
        line_lower = line.lower()
        
        # Netto
        if any(kw in line_lower for kw in ['razem netto', 'suma netto', 'wartość netto', 'total net']):
            amounts = AMOUNT_PATTERN.findall(line)
            if amounts:
                total_net = normalize_amount(amounts[-1])
        
        # VAT - various formats: "Total VAT", "VAT (23%)", "VAT amount" etc.
        if any(kw in line_lower for kw in ['razem vat', 'suma vat', 'kwota vat', 'total vat', 'vat (']):
            if 'faktura vat' not in line_lower and 'vat:' not in line_lower:  # Exclude headers
                amounts = AMOUNT_PATTERN.findall(line)
                if amounts:
                    # Take last amount, but not if it's a percentage (e.g. "23")
                    for amt in reversed(amounts):
                        normalized = normalize_amount(amt)
                        try:
                            if float(normalized) > 0.01 and float(normalized) < 100000:  # Realistic VAT amount
                                total_vat = normalized
                                break
                        except ValueError:
                            continue
        
        # Gross / Amount due
        if any(kw in line_lower for kw in ['razem brutto', 'suma brutto', 'do zapłaty', 'total gross', 'amount due']):
            amounts = AMOUNT_PATTERN.findall(line)
            if amounts:
                total_gross = normalize_amount(amounts[-1])
    
    # Fallback: if not found, take largest amounts
    if not total_gross:
        all_amounts = AMOUNT_PATTERN.findall(text)
        if all_amounts:
            amounts_float = []
            for amt in all_amounts:
                try:
                    amounts_float.append((float(normalize_amount(amt)), amt))
                except ValueError:
                    continue
            if amounts_float:
                amounts_float.sort(reverse=True)
                total_gross = normalize_amount(amounts_float[0][1])
    
    return total_net, total_vat, total_gross


def extract_company_names(text: str) -> Tuple[Optional[str], Optional[str]]:
    """
    Extracts company names: seller and buyer
    Heuristic: looks for "Seller" and "Buyer" sections
    """
    lines = text.split('\n')
    
    seller_name = None
    buyer_name = None
    
    in_seller_section = False
    in_buyer_section = False
    seller_lines = []
    buyer_lines = []
    
    for i, line in enumerate(lines):
        line_stripped = line.strip()
        line_lower = line_stripped.lower()
        
        # Detect seller section
        if any(kw in line_lower for kw in ['sprzedawca', 'seller', 'wystawca', 'vendor']):
            if 'nip' not in line_lower:  # Skip line with only tax ID
                in_seller_section = True
                in_buyer_section = False
                continue
        
        # Detect buyer section
        if any(kw in line_lower for kw in ['nabywca', 'buyer', 'odbiorca', 'customer']):
            if 'nip' not in line_lower:
                in_buyer_section = True
                in_seller_section = False
                continue
        
        # Detect section end (empty line, tax ID, date, etc.)
        if line_stripped == '' or any(kw in line_lower for kw in ['nip', 'data', 'invoice', 'faktura']):
            if len(line_stripped) < 50:  # Short line = probably section end
                in_seller_section = False
                in_buyer_section = False
        
        # Collect lines with company names
        if in_seller_section and line_stripped and 'nip' not in line_lower:
            # Skip lines with addresses (contain postal code digits)
            if not re.search(r'\d{2}-?\d{3}', line_stripped):
                seller_lines.append(line_stripped)
        
        if in_buyer_section and line_stripped and 'nip' not in line_lower:
            if not re.search(r'\d{2}-?\d{3}', line_stripped):
                buyer_lines.append(line_stripped)
    
    # Take first non-empty line as company name
    if seller_lines:
        seller_name = seller_lines[0]
        # Limit length
        if len(seller_name) > 100:
            seller_name = seller_name[:100]
    
    if buyer_lines:
        buyer_name = buyer_lines[0]
        if len(buyer_name) > 100:
            buyer_name = buyer_name[:100]
    
    return seller_name, buyer_name


def extract_bank_account(text: str) -> Optional[str]:
    """Extracts bank account number"""
    match = BANK_ACCOUNT_PATTERN.search(text)
    if match:
        account = match.group(1).strip()
        # Remove spaces for normalization
        account_normalized = account.replace(' ', '')
        # Add spaces every 4 characters for readability (IBAN format)
        if len(account_normalized) >= 26:  # IBAN ma min 15, polski 26
            account_formatted = ' '.join([account_normalized[i:i+4] for i in range(0, len(account_normalized), 4)])
            return account_formatted
        return account_normalized
    return None


def validate_amounts(net: Optional[str], vat: Optional[str], gross: Optional[str]) -> str:
    """
    Validates if amounts match: net + VAT = gross
    Returns: "OK", "WARNING", "ERROR" or None
    """
    if not net or not vat or not gross:
        return "INCOMPLETE"
    
    try:
        net_val = float(net)
        vat_val = float(vat)
        gross_val = float(gross)
        
        calculated_gross = net_val + vat_val
        diff = abs(calculated_gross - gross_val)
        
        # Tolerance 0.02 for rounding
        if diff <= 0.02:
            return "OK"
        elif diff <= 0.50:
            return f"WARNING: diff={diff:.2f}"
        else:
            return f"ERROR: diff={diff:.2f}"
    except (ValueError, TypeError):
        return "INVALID"


def parse_invoice_text(text: str, confidence: float) -> InvoiceData:
    """Parses invoice text and extracts all fields"""
    invoice_no = extract_invoice_number(text)
    issue_date, sale_date = extract_dates(text)
    seller_name, buyer_name = extract_company_names(text)
    seller_nip, buyer_nip = extract_nips(text)
    bank_account = extract_bank_account(text)
    currency = extract_currency(text)
    total_net, total_vat, total_gross = extract_amounts(text)
    amount_validation = validate_amounts(total_net, total_vat, total_gross)
    
    return InvoiceData(
        file_name="",  # Will be filled later
        page="1",      # Will be filled later
        invoice_no=invoice_no,
        issue_date=issue_date,
        sale_date=sale_date,
        seller_name=seller_name,
        seller_nip=seller_nip,
        buyer_name=buyer_name,
        buyer_nip=buyer_nip,
        bank_account=bank_account,
        currency=currency,
        total_net=total_net,
        total_vat=total_vat,
        total_gross=total_gross,
        amount_validation=amount_validation,
        raw_confidence=confidence
    )


# --- FILE PROCESSING ---

def process_image_file(file_path: Path, preprocess: bool = True, save_preview: bool = False, 
                       preview_dir: Optional[Path] = None) -> List[InvoiceData]:
    """Processes image file (JPG, PNG, etc.)"""
    try:
        img = Image.open(file_path)
        
        if preprocess:
            img = preprocess_image(img, enhance=True)
        
        if save_preview and preview_dir:
            preview_path = preview_dir / f"{file_path.stem}_preprocessed.png"
            img.save(preview_path)
            print(f"  Saved preview: {preview_path}")
        
        text, confidence = ocr_image(img)
        
        data = parse_invoice_text(text, confidence)
        data.file_name = file_path.name
        data.page = "1"
        
        return [data]
        
    except Exception as e:
        print(f"[ERROR] Error processing {file_path}: {e}")
        return []


def process_pdf_file(file_path: Path, preprocess: bool = True, save_preview: bool = False,
                     preview_dir: Optional[Path] = None, dpi: int = DEFAULT_DPI) -> List[InvoiceData]:
    """Processes PDF file (multi-page PDF = one document)"""
    try:
        images = pdf_to_images(str(file_path), dpi=dpi)
        
        # Collect text from all pages
        all_text = []
        confidences = []
        
        for page_num, img in enumerate(images, start=1):
            print(f"  Page {page_num}/{len(images)}...")
            
            if preprocess:
                img = preprocess_image(img, enhance=True)
            
            if save_preview and preview_dir:
                preview_path = preview_dir / f"{file_path.stem}_page{page_num}_preprocessed.png"
                img.save(preview_path)
            
            text, confidence = ocr_image(img)
            all_text.append(text)
            confidences.append(confidence)
        
        # Combine text from all pages
        combined_text = "\n\n".join(all_text)
        avg_confidence = sum(confidences) / len(confidences) if confidences else 0.0
        
        # Parse as one document
        data = parse_invoice_text(combined_text, avg_confidence)
        data.file_name = file_path.name
        data.page = f"1-{len(images)}" if len(images) > 1 else "1"
        
        return [data]  # Return one record for entire PDF
        
    except Exception as e:
        print(f"[ERROR] Error processing PDF {file_path}: {e}")
        return []


def process_file(file_path: Path, preprocess: bool = True, save_preview: bool = False,
                 preview_dir: Optional[Path] = None, dpi: int = DEFAULT_DPI) -> List[InvoiceData]:
    """Processes single file (PDF or image)"""
    ext = file_path.suffix.lower()
    
    if ext not in SUPPORTED_EXTENSIONS:
        print(f"[SKIP] Unsupported extension: {file_path}")
        return []
    
    print(f"[PROCESS] {file_path.name}...")
    
    if ext == '.pdf':
        return process_pdf_file(file_path, preprocess, save_preview, preview_dir, dpi=dpi)
    else:
        return process_image_file(file_path, preprocess, save_preview, preview_dir)


# --- SAVE TO CSV ---

def save_to_csv(data_list: List[InvoiceData], output_path: Path, mode: str = 'append'):
    """
    Saves data to CSV
    mode: 'append' = append to existing, 'overwrite' = overwrite
    """
    if not data_list:
        print("[WARN] No data to save")
        return
    
    df_new = pd.DataFrame([asdict(d) for d in data_list])
    
    if mode == 'append' and output_path.exists():
        # Read existing file
        df_existing = pd.read_csv(output_path)
        df_combined = pd.concat([df_existing, df_new], ignore_index=True)
        
        # Remove duplicates (by file_name - one file = one record)
        df_combined = df_combined.drop_duplicates(subset=['file_name'], keep='last')
        
        df_combined.to_csv(output_path, index=False)
        print(f"[OK] Appended {len(df_new)} rows to {output_path}")
    else:
        df_new.to_csv(output_path, index=False)
        print(f"[OK] Saved {len(df_new)} rows to {output_path}")


# --- MAIN ---

def main():
    parser = argparse.ArgumentParser(
        description='Invoice OCR to CSV - data extraction from PDF/JPG',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Usage examples:
  python invoice_ocr.py --input ./input --out ./output/csv/invoices.csv
  python invoice_ocr.py --input ./input --out invoices.csv --save-previews --no-preprocess
  python invoice_ocr.py --input invoice.pdf --out result.csv --dpi 400
        """
    )
    
    parser.add_argument('--input', required=True, help='Folder with invoices or single file')
    parser.add_argument('--out', required=True, help='Path to output CSV file')
    parser.add_argument('--save-previews', action='store_true', help='Save preprocessed images')
    parser.add_argument('--no-preprocess', action='store_true', help='Disable image preprocessing')
    parser.add_argument('--dpi', type=int, default=DEFAULT_DPI, help=f'DPI for PDF (default {DEFAULT_DPI})')
    parser.add_argument('--overwrite', action='store_true', help='Overwrite existing CSV instead of appending')
    
    args = parser.parse_args()
    
    # Check Tesseract
    if not setup_tesseract():
        sys.exit(1)
    
    input_path = Path(args.input)
    output_path = Path(args.out)
    
    # Create output folder if it doesn't exist
    output_path.parent.mkdir(parents=True, exist_ok=True)
    
    # Preview folder
    preview_dir = None
    if args.save_previews:
        preview_dir = output_path.parent.parent / 'preview'
        preview_dir.mkdir(parents=True, exist_ok=True)
    
    # Collect files to process
    files_to_process = []
    if input_path.is_file():
        files_to_process = [input_path]
    elif input_path.is_dir():
        for ext in SUPPORTED_EXTENSIONS:
            files_to_process.extend(input_path.glob(f'*{ext}'))
    else:
        print(f"[ERROR] Not found: {input_path}")
        sys.exit(1)
    
    if not files_to_process:
        print(f"[WARN] No files found to process in {input_path}")
        sys.exit(0)
    
    print(f"\n[INFO] Found {len(files_to_process)} files to process")
    print(f"[INFO] DPI: {args.dpi}")
    print(f"[INFO] Preprocessing: {'Disabled' if args.no_preprocess else 'Enabled'}")
    print()
    
    # Process files
    all_results = []
    for file_path in files_to_process:
        results = process_file(
            file_path,
            preprocess=not args.no_preprocess,
            save_preview=args.save_previews,
            preview_dir=preview_dir,
            dpi=args.dpi
        )
        all_results.extend(results)
    
    # Save to CSV
    if all_results:
        mode = 'overwrite' if args.overwrite else 'append'
        save_to_csv(all_results, output_path, mode=mode)
        
        print(f"\n[SUCCESS] Processed {len(all_results)} pages from {len(files_to_process)} files")
        print(f"[SUCCESS] Results saved to: {output_path}")
    else:
        print("\n[WARN] No data extracted")


if __name__ == '__main__':
    main()
