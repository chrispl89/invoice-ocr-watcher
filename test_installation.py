#!/usr/bin/env python3
"""
Installation Test - checks if all components are properly installed
"""
import sys

def test_python_packages():
    """Check if all Python packages are installed"""
    print("\n" + "="*60)
    print("TEST 1: Python Packages")
    print("="*60)
    
    packages = [
        'pytesseract',
        'pdf2image',
        'PIL',
        'cv2',
        'pandas',
        'numpy',
        'pypdf',
        'rapidfuzz',
        'dateutil'
    ]
    
    missing = []
    for pkg in packages:
        try:
            __import__(pkg)
            print(f"✓ {pkg:20s} - OK")
        except ImportError:
            print(f"✗ {pkg:20s} - MISSING")
            missing.append(pkg)
    
    if missing:
        print(f"\n⚠️  Missing packages: {', '.join(missing)}")
        return False
    else:
        print("\n✓ All Python packages installed!")
        return True


def test_tesseract():
    """Check if Tesseract is installed and available"""
    print("\n" + "="*60)
    print("TEST 2: Tesseract OCR")
    print("="*60)
    
    try:
        import pytesseract
        
        # Check version
        version = pytesseract.get_tesseract_version()
        print(f"✓ Tesseract version: {version}")
        
        # Check languages
        try:
            langs = pytesseract.get_languages()
            print(f"✓ Available languages: {', '.join(langs)}")
            
            if 'pol' in langs and 'eng' in langs:
                print("✓ Polish and English languages available!")
            elif 'eng' in langs:
                print("⚠️  English available, but Polish is missing")
                print("    Download: https://github.com/tesseract-ocr/tessdata/raw/main/pol.traineddata")
            else:
                print("⚠️  Languages not configured properly")
            
            return True
        except Exception as e:
            print(f"⚠️  Cannot check languages: {e}")
            return True
            
    except Exception as e:
        print(f"✗ Tesseract not found!")
        print("\nInstall Tesseract:")
        print("  Windows: https://github.com/UB-Mannheim/tesseract/wiki")
        print("  macOS:   brew install tesseract")
        print("  Linux:   sudo apt-get install tesseract-ocr tesseract-ocr-pol")
        return False
    except Exception as e:
        print(f"✗ Error checking Tesseract: {e}")
        return False


def test_poppler():
    """Check if Poppler is installed (for PDF) or PyMuPDF as alternative"""
    print("\n" + "="*60)
    print("TEST 3: PDF Support (PyMuPDF or Poppler)")
    print("="*60)
    
    # Check PyMuPDF (preferred)
    try:
        import fitz
        print(f"✓ PyMuPDF installed: v{fitz.version}")
        print("  → PyMuPDF does NOT require Poppler! ✓")
        return True
    except ImportError:
        print("⚠️  PyMuPDF not installed")
    
    # Check pdf2image + Poppler (alternative)
    try:
        from pdf2image import convert_from_path
        import shutil
        
        # Check if pdftoppm is available
        pdftoppm = shutil.which('pdftoppm')
        if pdftoppm:
            print(f"✓ pdf2image + Poppler found: {pdftoppm}")
            return True
        else:
            print("⚠️  pdf2image installed, but Poppler is missing")
    except ImportError:
        print("⚠️  pdf2image not installed")
    
    # No option works
    print("\n❌ No PDF support!")
    print("\nInstall one of the options:")
    print("  OPTION 1 (RECOMMENDED): pip install pymupdf")
    print("  OPTION 2: Install Poppler")
    print("    Windows: https://github.com/oschwartz10612/poppler-windows/releases")
    print("    macOS:   brew install poppler")
    print("    Linux:   sudo apt-get install poppler-utils")
    return False


def test_script():
    """Check if main script works"""
    print("\n" + "="*60)
    print("TEST 4: invoice_ocr.py script")
    print("="*60)
    
    try:
        import invoice_ocr
        print("✓ Script imports correctly")
        return True
    except Exception as e:
        print(f"✗ Error importing script: {e}")
        return False


def main():
    print("\n" + "="*60)
    print("  INSTALLATION TEST - INVOICE OCR")
    print("="*60)
    
    results = {
        'Python Packages': test_python_packages(),
        'Tesseract OCR': test_tesseract(),
        'PDF Support': test_poppler(),
        'Main Script': test_script()
    }
    
    print("\n" + "="*60)
    print("  SUMMARY")
    print("="*60)
    
    for name, result in results.items():
        status = "✓ OK" if result else "✗ PROBLEM"
        print(f"{name:20s}: {status}")
    
    print("\n" + "="*60)
    
    if all(results.values()):
        print("✓✓✓ INSTALLATION COMPLETE - EVERYTHING WORKS! ✓✓✓")
        print("\nYou can now use the invoice OCR system.")
        print("Drop invoices to input/ folder and run:")
        print("  python invoice_ocr.py --input ./input --out ./output/csv/invoices.csv")
        print("="*60)
        sys.exit(0)
    else:
        print("⚠️⚠️⚠️ INSTALLATION INCOMPLETE ⚠️⚠️⚠️")
        print("\nFix the above problems before using the system.")
        print("See: README.md for detailed instructions")
        print("="*60)
        sys.exit(1)


if __name__ == '__main__':
    main()
