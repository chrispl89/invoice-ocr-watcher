# 🚀 Quick Start Guide

Get up and running in 5 minutes!

## Step 1: Install Tesseract OCR

**Windows:**
1. Download: https://github.com/UB-Mannheim/tesseract/wiki
2. Run installer: `tesseract-ocr-w64-setup-5.x.x.exe`
3. **Important:** Check "Additional language data" and select your language (e.g., Polish)
4. Default install location: `C:\Program Files\Tesseract-OCR\`

**macOS:**
```bash
brew install tesseract
```

**Linux:**
```bash
sudo apt-get install tesseract-ocr tesseract-ocr-eng
# For Polish:
sudo apt-get install tesseract-ocr-pol
```

## Step 2: Install Python Dependencies

```bash
# Create virtual environment
python -m venv .venv

# Activate it
.venv\Scripts\activate  # Windows
# or
source .venv/bin/activate  # Linux/macOS

# Install dependencies
pip install -r requirements.txt
```

## Step 3: Test Installation

```bash
python test_installation.py
```

You should see:
```
✓ Python Packages    : ✓ OK
✓ Tesseract OCR      : ✓ OK
✓ PDF Support        : ✓ OK (PyMuPDF)
✓ Main Script        : ✓ OK
```

## Step 4: Process Your First Invoice

**Option A: One-time processing**

1. Drop invoice (PDF or JPG) into `input/` folder
2. Run:
```bash
python invoice_ocr.py --input ./input --out ./output/csv/invoices.csv
```
3. Check results in `output/csv/invoices.csv`

**Option B: Automatic monitoring**

1. Start watcher:
```bash
python watcher.py
# or on Windows:
start_watcher.bat
```

2. Drop invoices into `input/` folder - they will be processed automatically!

3. Watch logs in terminal or `watcher.log` file

4. Results saved to `output/csv/invoices.csv`

## 🎯 Usage Examples

### Higher quality (slower):
```bash
python invoice_ocr.py --input ./input --out results.csv --dpi 400
```

### Without preprocessing (for high-quality scans):
```bash
python invoice_ocr.py --input ./input --out results.csv --no-preprocess
```

### With preview (see preprocessed images):
```bash
python invoice_ocr.py --input ./input --out results.csv --save-previews
```

### Watcher with higher DPI:
```bash
python watcher.py --dpi 400
```

## 📊 What Gets Extracted?

The system extracts:
- Invoice number
- Issue and sale dates
- Company names (seller & buyer)
- Tax IDs (NIP/VAT numbers)
- Bank account
- Amounts (net, VAT, gross)
- Currency
- Amount validation (checks if net + VAT = gross)

## 🔧 Troubleshooting

### "Tesseract not found"
→ Install Tesseract (see Step 1)
→ On Windows, add to PATH: `C:\Program Files\Tesseract-OCR`

### Low accuracy (raw_confidence < 70)
→ Increase DPI: `--dpi 400`
→ Ensure scans are straight (not rotated)
→ Use good quality scans (300+ DPI recommended)

### Empty fields in CSV
→ Check `raw_confidence` value
→ Invoice format may be non-standard
→ Use `--save-previews` to debug

## 📚 Next Steps

- Read full [README.md](README.md) for detailed documentation
- Install as Windows Service for 24/7 operation: `install_as_service.ps1`
- Configure custom input/output paths
- Integrate with your ERP system

---

**Ready to process invoices! 🎉**

Drop your first invoice into `input/` and run `start_watcher.bat`
