#!/usr/bin/env python3
"""
Automatic Invoice Monitoring and Processing
Watches input/ folder and automatically processes new files
"""
import os
import sys
import time
import argparse
from pathlib import Path
from datetime import datetime
from typing import Set
import logging

from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler, FileCreatedEvent, FileModifiedEvent

# Import functions from main script
from invoice_ocr import (
    process_file, 
    save_to_csv, 
    SUPPORTED_EXTENSIONS,
    setup_tesseract
)

# Logging configuration
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('watcher.log'),
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)


class InvoiceWatcher(FileSystemEventHandler):
    """Handler for monitoring and processing invoices"""
    
    def __init__(self, output_csv: Path, preprocess: bool = True, dpi: int = 300):
        super().__init__()
        self.output_csv = output_csv
        self.preprocess = preprocess
        self.dpi = dpi
        self.processing: Set[str] = set()  # Currently processing files
        self.processed: Set[str] = set()   # Already processed files
        
        # Load list of already processed files from CSV if exists
        self._load_processed_files()
        
        logger.info(f"Watcher initialized. Output: {output_csv}")
    
    def _load_processed_files(self):
        """Load list of already processed files from CSV"""
        if self.output_csv.exists():
            try:
                import pandas as pd
                df = pd.read_csv(self.output_csv)
                if 'file_name' in df.columns:
                    self.processed = set(df['file_name'].unique())
                    logger.info(f"Loaded {len(self.processed)} processed files")
            except Exception as e:
                logger.warning(f"Cannot load processed files list: {e}")
    
    def on_created(self, event):
        """Called when a file is created"""
        if event.is_directory:
            return
        self._process_event(event.src_path, "CREATED")
    
    def on_modified(self, event):
        """Called when a file is modified"""
        if event.is_directory:
            return
        self._process_event(event.src_path, "MODIFIED")
    
    def _process_event(self, file_path: str, event_type: str):
        """Process file event"""
        path = Path(file_path)
        
        # Check extension
        if path.suffix.lower() not in SUPPORTED_EXTENSIONS:
            return
        
        filename = path.name
        
        # Check if already being processed or processed
        if filename in self.processing:
            logger.debug(f"File {filename} is already being processed, skipping")
            return
        
        if filename in self.processed:
            logger.debug(f"File {filename} has already been processed, skipping")
            return
        
        # Wait until file is fully written
        if not self._wait_for_file(path):
            logger.warning(f"Timeout waiting for file {filename}")
            return
        
        # Process file
        self.processing.add(filename)
        logger.info(f"[{event_type}] Processing: {filename}")
        
        try:
            results = process_file(
                path,
                preprocess=self.preprocess,
                save_preview=False,
                preview_dir=None,
                dpi=self.dpi
            )
            
            if results:
                save_to_csv(results, self.output_csv, mode='append')
                self.processed.add(filename)
                logger.info(f"✓ Completed: {filename} ({len(results)} pages)")
            else:
                logger.warning(f"✗ No data from file: {filename}")
                
        except Exception as e:
            logger.error(f"✗ Error processing {filename}: {e}", exc_info=True)
        finally:
            self.processing.discard(filename)
    
    def _wait_for_file(self, path: Path, timeout: int = 10) -> bool:
        """
        Wait until file is fully written and available for reading.
        Returns True if file is ready, False if timeout.
        """
        start_time = time.time()
        last_size = -1
        
        while time.time() - start_time < timeout:
            try:
                # Check if file exists and is accessible
                if not path.exists():
                    time.sleep(0.1)
                    continue
                
                current_size = path.stat().st_size
                
                # If size hasn't changed for 1s, file is ready
                if current_size == last_size and current_size > 0:
                    # Try to open the file
                    with open(path, 'rb') as f:
                        f.read(1)
                    return True
                
                last_size = current_size
                time.sleep(0.5)
                
            except (OSError, IOError):
                # File is still being written
                time.sleep(0.5)
        
        return False


def run_watcher(input_dir: Path, output_csv: Path, preprocess: bool = True, dpi: int = 300):
    """
    Run watcher in continuous mode
    """
    # Check Tesseract
    if not setup_tesseract():
        logger.error("Tesseract OCR is not installed!")
        sys.exit(1)
    
    # Create folders if they don't exist
    input_dir.mkdir(parents=True, exist_ok=True)
    output_csv.parent.mkdir(parents=True, exist_ok=True)
    
    # Process existing files at startup
    logger.info("Scanning existing files...")
    existing_files = list(input_dir.glob('*'))
    existing_files = [f for f in existing_files if f.suffix.lower() in SUPPORTED_EXTENSIONS]
    
    if existing_files:
        logger.info(f"Found {len(existing_files)} existing files")
        handler = InvoiceWatcher(output_csv, preprocess, dpi)
        for file_path in existing_files:
            handler._process_event(str(file_path), "INITIAL")
    
    # Start monitoring
    event_handler = InvoiceWatcher(output_csv, preprocess, dpi)
    observer = Observer()
    observer.schedule(event_handler, str(input_dir), recursive=False)
    observer.start()
    
    logger.info("="*60)
    logger.info("WATCHER STARTED - monitoring files...")
    logger.info(f"Folder: {input_dir.absolute()}")
    logger.info(f"Output: {output_csv.absolute()}")
    logger.info(f"DPI: {dpi}, Preprocessing: {preprocess}")
    logger.info("Drop invoices to input/ folder to process them")
    logger.info("Press Ctrl+C to stop")
    logger.info("="*60)
    
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        logger.info("\nStopping watcher...")
        observer.stop()
    
    observer.join()
    logger.info("Watcher stopped")


def main():
    parser = argparse.ArgumentParser(
        description='Automatic invoice monitoring and processing',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Usage examples:
  # Basic - monitor ./input and save to ./output/csv/invoices.csv
  python watcher.py
  
  # Custom paths
  python watcher.py --input C:\\Invoices --out C:\\Invoices\\results.csv
  
  # Higher resolution for PDF
  python watcher.py --dpi 400
  
  # Without preprocessing
  python watcher.py --no-preprocess

NOTE: Script runs in continuous mode. Press Ctrl+C to stop
        """
    )
    
    parser.add_argument(
        '--input',
        type=Path,
        default=Path('./input'),
        help='Folder to monitor (default: ./input)'
    )
    parser.add_argument(
        '--out',
        type=Path,
        default=Path('./output/csv/invoices.csv'),
        help='Output CSV file (default: ./output/csv/invoices.csv)'
    )
    parser.add_argument(
        '--dpi',
        type=int,
        default=300,
        help='DPI for PDF (default: 300)'
    )
    parser.add_argument(
        '--no-preprocess',
        action='store_true',
        help='Disable image preprocessing'
    )
    
    args = parser.parse_args()
    
    run_watcher(
        input_dir=args.input,
        output_csv=args.out,
        preprocess=not args.no_preprocess,
        dpi=args.dpi
    )


if __name__ == '__main__':
    main()
