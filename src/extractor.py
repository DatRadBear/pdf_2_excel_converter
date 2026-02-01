"""
Module for extracting data from invoice images and PDFs.
Uses Tesseract OCR for text extraction and regex/heuristics for parsing.
"""

import re
import pytesseract
from pdf2image import convert_from_bytes


# Helper function to clean text
def clean_text(text):
    """Removes leading/trailing whitespace."""
    return text.strip()

def convert_pdf_to_image(file_bytes):
    """
    Converts the first page of a PDF file (in bytes) to a PIL Image.
    """
    try:
        images = convert_from_bytes(file_bytes)
        if images:
            return images[0] # Return the first page
        return None
    except Exception as e: # pylint: disable=broad-exception-caught
        print(f"Error converting PDF: {e}")
        return None

def extract_text_from_image(image):
    """
    Uses Tesseract OCR to extract text from a PIL Image.
    """
    try:
        # Pytesseract usually works better on high-contrast images.
        # Minimal preprocessing can be added here if needed.
        text = pytesseract.image_to_string(image)
        return text
    except Exception as e: # pylint: disable=broad-exception-caught
        print(f"Error extracting text: {e}")
        return ""

def parse_currency(curr_str):
    """
    Cleans a currency string like '$1,234.56' to float 1234.56
    """
    if not curr_str:
        return 0.0
    # Remove all non-numeric chars except '.'
    # Also handle cases where ',' is used as decimal separator (European)
    # Simplified for now to assume '.' is decimal
    clean = re.sub(r'[^\d.]', '', curr_str)
    try:
        return float(clean)
    except ValueError:
        return 0.0

def parse_invoice_data(text): # pylint: disable=too-many-locals, too-many-statements, too-many-branches
    """
    Parses the raw text to extract:
    - Vendor Name
    - Invoice Number
    - Invoice Date
    - Total Amount
    - Tax Amount
    """
    lines = [line.strip() for line in text.split('\n') if line.strip()]

    data = {
        "Vendor Name": "",
        "Invoice Number": "",
        "Invoice Date": "",
        "Total Amount": 0.0,
        "Tax Amount": 0.0
    }

    # --- 1. Vendor Name ---
    # Strategy: Keyword Anchor -> Fallback to top text
    vendor_keywords = ["Vendor:", "From:", "Remit To:", "Pay To:", "Billed By:"]
    found_vendor = False

    # Check top 20 lines for keywords
    for i, line in enumerate(lines[:20]):
        for keyword in vendor_keywords:
            if keyword.lower() in line.lower():
                # Extract text after the keyword
                parts = re.split(re.escape(keyword), line, flags=re.IGNORECASE)
                if len(parts) > 1 and parts[1].strip():
                    data["Vendor Name"] = parts[1].strip()
                    found_vendor = True
                # Sometimes the name is on the next line
                elif i + 1 < len(lines):
                    data["Vendor Name"] = lines[i+1].strip()
                    found_vendor = True

                if found_vendor:
                    break
        if found_vendor:
            break

    if not found_vendor:
        # Fallback: First significant text block that isn't a generic header
        ignore_words = [
            "INVOICE", "STATEMENT", "BILL", "RECEIPT",
            "TAX INVOICE", "CREDIT NOTE", "ORIGINAL", "COPY", "PAGE"
        ]
        for line in lines[:10]:
            # Skip short lines or lines with just numbers/dates
            if len(line) < 4:
                continue

            is_ignored = any(word in line.upper() for word in ignore_words)
            if is_ignored:
                continue

            # Check if it looks like a date (e.g. 12/12/2024)
            if re.search(r'\d{1,2}[/-]\d{1,2}[/-]\d{2,4}', line):
                continue

            # If we passed filters, assume this is the vendor
            data["Vendor Name"] = line
            break

    # --- 2. Invoice Number ---
    # Strategy: Regex for Invoice No, Inv #, etc.
    # Look for "Invoice" followed by some separator and then alphanumeric
    inv_patterns = [
        r"(?i)Invoice\s*(?:#|No\.?|Number|ID)?\s*[:.]?\s*([A-Za-z0-9\-\/]{3,})",
        r"(?i)Inv\.?\s*(?:#|No\.?)\s*[:.]?\s*([A-Za-z0-9\-\/]{3,})"
    ]

    for line in lines:
        for pattern in inv_patterns:
            match = re.search(pattern, line)
            if match:
                data["Invoice Number"] = match.group(1).strip()
                break
        if data["Invoice Number"]:
            break

    # --- 3. Invoice Date ---
    # Strategy: Regex for common date formats
    date_patterns = [
        r"\b(\d{1,2}[/-]\d{1,2}[/-]\d{2,4})\b",             # MM/DD/YYYY or DD/MM/YYYY
        r"\b(\d{4}[/-]\d{1,2}[/-]\d{1,2})\b",               # YYYY-MM-DD
        # Mon DD, YYYY
        r"\b((?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\.?\s+\d{1,2},?\s+\d{4})\b",
        # DD Mon YYYY
        r"\b(\d{1,2}\s+(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\.?\s+\d{4})\b"
    ]

    # Priority: Look for "Date:" keyword first
    date_found = False

    # First pass: Look for lines with 'Date' keyword
    for line in lines:
        if "date" in line.lower() and "due" not in line.lower():
            for pattern in date_patterns:
                match = re.search(pattern, line)
                if match:
                    data["Invoice Date"] = match.group(1)
                    date_found = True
                    break
        if date_found:
            break

    # Second pass: Scan all lines if not found
    if not date_found:
        for line in lines:
            # simple filter: don't check lines that are clearly not dates (too short)
            if len(line) < 6:
                continue
            for pattern in date_patterns:
                match = re.search(pattern, line)
                if match:
                    data["Invoice Date"] = match.group(1)
                    date_found = True
                    break
            if date_found:
                break

    # --- 4. Amounts (Total & Tax) ---
    # Currency regex: Matches $1,234.56 or 1,234.56 or 1234.56
    # We require a decimal point to avoid picking up years (2024) or invoice numbers as amounts
    price_pattern = r"[\$£€]?\s?(\d{1,3}(?:,\d{3})*\.\d{2})"

    potential_totals = []
    potential_taxes = []

    all_amounts = []

    for line in lines:
        matches = re.findall(price_pattern, line)
        for m in matches:
            val = parse_currency(m)
            if val <= 0:
                continue

            all_amounts.append(val)
            line_lower = line.lower()

            # Classification
            if "tax" in line_lower or "vat" in line_lower or "gst" in line_lower:
                potential_taxes.append(val)

            if "total" in line_lower or "amount due" in line_lower or "balance" in line_lower:
                if "subtotal" not in line_lower:
                    potential_totals.append(val)

    # Resolve Total
    if potential_totals:
        data["Total Amount"] = max(potential_totals)
    elif all_amounts:
        # Fallback: Largest amount found in the document
        data["Total Amount"] = max(all_amounts)

    # Resolve Tax
    if potential_taxes:
        data["Tax Amount"] = max(potential_taxes)

    return data
