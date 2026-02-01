"""
Streamlit application for Invoice Data Extractor.
Uploads files, processes them using extractor logic, and exports to Excel.
"""

import io
import streamlit as st
import pandas as pd
from PIL import Image
from extractor import convert_pdf_to_image, extract_text_from_image, parse_invoice_data

st.set_page_config(page_title="Invoice Extractor", layout="wide")

st.title("📄 Invoice Data Extractor")
st.markdown("""
Upload your invoices (PDF, PNG, JPG) to extract header-level data automatically.
The app extracts: **Vendor Name, Invoice Number, Date, Total Amount, Tax Amount**.
""")

uploaded_files = st.file_uploader(
    "Upload Invoices",
    accept_multiple_files=True,
    type=['pdf', 'png', 'jpg', 'jpeg']
)

if uploaded_files:
    st.write(f"Processing {len(uploaded_files)} files...")
    progress_bar = st.progress(0)

    data_list = []

    for i, file in enumerate(uploaded_files):
        try:
            image = None
            # file.read() moves the cursor, so for PDFs we read bytes.
            # For Images, PIL.Image.open() accepts the file-like object directly.

            if file.type == "application/pdf":
                # pdf2image needs bytes
                file_bytes = file.read()
                image = convert_pdf_to_image(file_bytes)
            else:
                image = Image.open(file)

            if image:
                # Extract text
                text = extract_text_from_image(image)

                # Parse data
                data = parse_invoice_data(text)
                data['Filename'] = file.name # Add filename as the first column ideally

                # Reorder to put Filename first
                ordered_data = {'Filename': data['Filename']}
                ordered_data.update({k: v for k, v in data.items() if k != 'Filename'})

                data_list.append(ordered_data)
            else:
                st.error(f"Could not convert {file.name} to image.")

        except Exception as e: # pylint: disable=broad-exception-caught
            st.error(f"Error processing {file.name}: {str(e)}")

        # Update progress
        progress_bar.progress((i + 1) / len(uploaded_files))

    if data_list:
        st.success("Extraction Complete!")

        df = pd.DataFrame(data_list)

        # Display Data
        st.subheader("Extracted Data")
        st.dataframe(df, use_container_width=True)

        # Excel Export
        output = io.BytesIO()
        with pd.ExcelWriter(output, engine='openpyxl') as writer: # pylint: disable=abstract-class-instantiated
            df.to_excel(writer, index=False)
        xlsx_data = output.getvalue()

        st.download_button(
            label="📥 Download as Excel",
            data=xlsx_data,
            file_name="extracted_invoices.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        )
    else:
        st.warning("No data extracted. Please check your files.")
