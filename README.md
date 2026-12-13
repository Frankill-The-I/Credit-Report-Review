# Stateless Credit Report Comparator

A privacy-first web application built with **Python**, **Flask**, **`pdfplumber`**, and **ReportLab** that compares two consumer credit reports (Equifax, TransUnion, or Experian) in memory without persisting personally identifiable information (PII), identifying removed derogatory accounts and hard inquiries and generating an executive PDF summary.

## Project Status
**Functional Prototype / In Active Refinement** — In-memory PDF ingestion, text extraction, comparative account/inquiry analysis, and automated PDF summary export are implemented. Additional layout variations and bureau edge-case parsers are being refined.

## Key Features
- **Zero-Retention / Stateless Processing:** Uploaded credit report PDFs are processed strictly in memory (`io.BytesIO`) and discarded immediately after comparison—no database or disk storage of sensitive consumer data.
- **Automated PDF Parsing (`pdfplumber`):** Extracts account tradelines, derogatory remarks, and inquiry sections from multi-page credit bureau reports.
- **Before-vs-After Comparison Engine:** Diffs baseline and updated reports to highlight removed negative items, deleted inquiries, and account status changes.
- **Executive PDF Export (`ReportLab`):** Generates a clean, downloadable comparison summary report ready for client review.

## Tech Stack
- **Backend:** Python, Flask
- **PDF Extraction:** `pdfplumber`
- **PDF Generation:** ReportLab
- **Architecture:** Stateless in-memory request/response pipeline (no PII persistence)

## Setup & Local Run
1. Clone the repository and enter the project folder:
   ```bash
   git clone https://github.com/Frankill-The-I/Credit-Report-Review.git
   cd Credit-Report-Review

2. Create and activate a virtual environment, then install dependencies:
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   pip install flask pdfplumber reportlab

3. Run the application:
   python app.py

4. Open http://localhost:5000 in your browser, upload two credit report PDFs (previous vs. current), and download the generated executive summary.
