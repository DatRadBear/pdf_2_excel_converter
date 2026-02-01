# Invoice Data Extractor

This is a Streamlit web application that automates the extraction of header-level data from invoices (PDF, PNG, JPG, JPEG).

## Features

*   **Supported Formats:** PDF, JPG, PNG, JPEG.
*   **Extracted Fields:**
    *   Vendor Name
    *   Invoice Number
    *   Invoice Date
    *   Total Amount
    *   Tax Amount
*   **Output:** Downloadable Excel file (.xlsx) with tidy data structure.

## Setup

1.  **Install System Dependencies:**
    You need `tesseract-ocr` and `poppler-utils` installed on your machine.
    *   Ubuntu/Debian: `sudo apt-get install tesseract-ocr poppler-utils`
    *   MacOS: `brew install tesseract poppler`

2.  **Install Python Dependencies:**
    ```bash
    pip install -r requirements.txt
    ```

## Usage

Run the app using Streamlit:

```bash
streamlit run src/app.py
```

## How it Works

1.  Upload one or multiple invoice files.
2.  The app converts PDFs to images (using `pdf2image`) and processes images using `pytesseract` (OCR).
3.  Heuristic algorithms and Regex patterns extract key fields.
4.  Review the extracted data in the table.
5.  Download the results as an Excel file.
