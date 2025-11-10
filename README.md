# 📄 Invoice OCR Watcher

Automatic invoice processing system with OCR (Optical Character Recognition). Drop PDF/JPG invoices into a folder and get structured CSV data automatically.

## ✨ Features

- 🔍 **Automatic OCR** using Tesseract (free, open-source, on-premise)
- 📁 **File monitoring** - watches folder and processes new files automatically
- 📊 **Data extraction**:
  - Invoice number
  - Issue and sale dates
  - Company names (seller & buyer)
  - Tax IDs (NIP)
  - Bank account number
  - Amounts (net, VAT, gross)
  - Currency
  - Amount validation (checks if net + VAT = gross)
- 📄 **Multi-page PDF support** - combines all pages into one record
- 🖼️ **Image preprocessing** for better OCR quality
- 💾 **CSV export** with deduplication
- 🔄 **Continuous monitoring** or one-time batch processing
- 🪟 **Windows Service** support (24/7 operation)

## 🚀 Quick Start

### Prerequisites

- Python 3.8+
- Tesseract OCR

### Installation

1. **Clone the repository**
```bash
git clone https://github.com/chrispl89/invoice-ocr-watcher.git
cd invoice-ocr-watcher
```

2. **Install Python dependencies**
```bash
python -m venv .venv
.venv\Scripts\activate  # Windows
# or
source .venv/bin/activate  # Linux/macOS

pip install -r requirements.txt
```

3. **Install Tesseract OCR**

**Windows:**
- Download: https://github.com/UB-Mannheim/tesseract/wiki
- During installation, select **Polish language** (or your language)

**macOS:**
```bash
brew install tesseract
```

**Linux:**
```bash
sudo apt-get install tesseract-ocr tesseract-ocr-pol
```

4. **Test installation**
```bash
python test_installation.py
```

## 📖 Usage

### Mode 1: One-time processing

Process all files in `input/` folder:

```bash
python invoice_ocr.py --input ./input --out ./output/csv/invoices.csv
```

### Mode 2: Continuous monitoring (automatic)

Start watcher - automatically processes new files:

```bash
python watcher.py
# or
start_watcher.bat  # Windows
```

Drop invoices into `input/` folder and they will be processed automatically!

### Mode 3: Windows Service (24/7)

Install as Windows service:

```powershell
.\install_as_service.ps1  # Run as Administrator
nssm start Invoice-OCR-Watcher
```

## 📊 Output Format

CSV file with extracted data:

| Field | Description | Example |
|-------|-------------|---------|
| file_name | Source file | invoice_001.pdf |
| page | Page number(s) | 1-2 |
| invoice_no | Invoice number | INV/2025/001 |
| issue_date | Issue date | 2025-01-15 |
| sale_date | Sale date | 2025-01-14 |
| seller_name | Seller company name | ACME Corp |
| seller_nip | Seller tax ID | 1234567890 |
| buyer_name | Buyer company name | Client Ltd |
| buyer_nip | Buyer tax ID | 0987654321 |
| bank_account | Bank account (IBAN) | PL12 3456... |
| currency | Currency | PLN |
| total_net | Net amount | 1000.00 |
| total_vat | VAT amount | 230.00 |
| total_gross | Gross amount | 1230.00 |
| amount_validation | Validation status | OK |
| raw_confidence | OCR confidence (0-100) | 87.5 |

### Amount Validation

- `OK` - amounts match (net + VAT = gross)
- `WARNING: diff=X` - difference < 0.50 (possible rounding)
- `ERROR: diff=X` - difference > 0.50 (check OCR!)
- `INCOMPLETE` - one or more amounts missing
- `INVALID` - parsing error

## ⚙️ Configuration

### Command-line options

**invoice_ocr.py:**
```bash
python invoice_ocr.py --input ./input --out results.csv --dpi 400 --save-previews
```

Options:
- `--input` - Input folder (default: `./input`)
- `--out` - Output CSV file (default: `./output/csv/invoices.csv`)
- `--dpi` - DPI for PDF rendering (default: 300)
- `--no-preprocess` - Disable image preprocessing
- `--save-previews` - Save preprocessed images

**watcher.py:**
```bash
python watcher.py --input ./input --out results.csv --dpi 400
```

Options:
- `--input` - Folder to monitor (default: `./input`)
- `--out` - Output CSV file (default: `./output/csv/invoices.csv`)
- `--dpi` - DPI for PDF (default: 300)
- `--no-preprocess` - Disable preprocessing

## 🐛 Troubleshooting

### Low OCR accuracy
- Increase DPI: `--dpi 400` or `--dpi 600`
- Ensure scans are straight (not rotated)
- Use good quality scans (300+ DPI)

### Missing data in CSV
- Check OCR confidence (`raw_confidence` field)
- Use `--save-previews` to see preprocessed images
- Invoice format may be non-standard

### Watcher not detecting files
- Check file extensions (.pdf, .jpg, .png)
- Check folder permissions
- Review logs: `watcher.log`

## 📁 Project Structure

```
invoice-ocr-watcher/
├── invoice_ocr.py           # Main OCR script
├── watcher.py               # File monitoring script
├── test_installation.py     # Installation test
├── requirements.txt         # Python dependencies
├── start_watcher.bat        # Windows launcher
├── install_as_service.ps1   # Windows service installer
├── .gitignore
├── README.md
├── input/                   # Drop invoices here
└── output/
    └── csv/                 # Results

```

## 🛠️ Technical Stack

- **OCR Engine:** Tesseract 5.x
- **PDF Rendering:** PyMuPDF (doesn't require Poppler!)
- **Image Processing:** OpenCV, Pillow
- **File Monitoring:** watchdog
- **Data Processing:** pandas, numpy
- **Text Matching:** rapidfuzz

## 📝 License

MIT License - feel free to use in your projects!

## 🤝 Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

## ⭐ Star History

If you find this project useful, please consider giving it a star!

---
