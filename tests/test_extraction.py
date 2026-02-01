"""
Unit tests for invoice extraction logic.
"""

import sys
import os
import unittest
from PIL import Image, ImageDraw, ImageFont

# Add src to path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'src')))

try:
    from extractor import extract_text_from_image, parse_invoice_data
except ImportError:
    # Fallback if running directly
    from src.extractor import extract_text_from_image, parse_invoice_data

class TestInvoiceExtraction(unittest.TestCase):
    """Test class for extraction logic."""

    def setUp(self):
        """Generate a dummy invoice image for testing."""
        self.image_path = "test_invoice.png"
        self._create_dummy_invoice(self.image_path)

    def tearDown(self):
        """Clean up the dummy image."""
        if os.path.exists(self.image_path):
            os.remove(self.image_path)

    def _create_dummy_invoice(self, filename):
        """Creates a simple invoice image."""
        img = Image.new('RGB', (800, 1000), color='white')
        d = ImageDraw.Draw(img)

        # simple font
        try:
            # Try to load a known font on Linux systems
            font_path = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
            if os.path.exists(font_path):
                font = ImageFont.truetype(font_path, 20)
                title_font = ImageFont.truetype(font_path, 30)
            else:
                font = ImageFont.load_default()
                title_font = ImageFont.load_default()
        except Exception: # pylint: disable=broad-exception-caught
            font = ImageFont.load_default()
            title_font = ImageFont.load_default()

        # Draw text
        d.text((50, 50), "ACME Corp", font=title_font, fill=(0,0,0))
        d.text((50, 100), "Vendor: Generic Supplies Inc.", font=font, fill=(0,0,0))
        d.text((50, 130), "Date: 12/25/2023", font=font, fill=(0,0,0))
        d.text((50, 160), "Invoice #: INV-1001", font=font, fill=(0,0,0))

        d.text((50, 250), "Description          Amount", font=font, fill=(0,0,0))
        d.text((50, 280), "Product A            $100.00", font=font, fill=(0,0,0))
        d.text((50, 310), "Product B            $50.00", font=font, fill=(0,0,0))

        d.text((50, 400), "Subtotal: $150.00", font=font, fill=(0,0,0))
        d.text((50, 430), "Tax (10%): $15.00", font=font, fill=(0,0,0))
        d.text((50, 460), "Total: $165.00", font=font, fill=(0,0,0))

        img.save(filename)

    def test_extraction(self):
        """Test the full extraction pipeline on the dummy image."""
        image = Image.open(self.image_path)

        # Extract text
        text = extract_text_from_image(image)
        # Parse data
        data = parse_invoice_data(text)

        # Assertions
        # Vendor Name: Check if "Generic Supplies Inc." is in the extracted vendor name
        # The OCR might extract "Vendor: Generic Supplies Inc." entirely or just the name depending on splitting
        vendor_name = data.get("Vendor Name", "")
        print(f"DEBUG: Vendor Name extracted: {vendor_name}")
        self.assertIn("Generic Supplies Inc.", vendor_name)

        self.assertEqual(data.get("Invoice Number"), "INV-1001")
        self.assertEqual(data.get("Invoice Date"), "12/25/2023")
        self.assertEqual(data.get("Total Amount"), 165.0)
        self.assertEqual(data.get("Tax Amount"), 15.0)

if __name__ == '__main__':
    unittest.main()
