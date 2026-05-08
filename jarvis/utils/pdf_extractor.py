import os
import fitz  # PyMuPDF


class PDFExtractor:
    """Extract text from downloaded PDF files."""

    @staticmethod
    def extract_text(pdf_path: str) -> str:
        """
        Extract text from a PDF file using PyMuPDF.
        Returns the full text content.
        """
        if not os.path.exists(pdf_path):
            return ""

        try:
            doc = fitz.open(pdf_path)
            text_parts = []

            for page_num in range(len(doc)):
                page = doc[page_num]
                text = page.get_text("text")
                if text.strip():
                    text_parts.append(text)

            doc.close()
            full_text = "\n\n".join(text_parts)

            # Basic cleanup
            full_text = full_text.replace("\x00", "")
            # Remove excessive whitespace while preserving paragraph breaks
            lines = full_text.split("\n")
            cleaned_lines = []
            for line in lines:
                stripped = line.strip()
                if stripped:
                    cleaned_lines.append(stripped)
                elif cleaned_lines and cleaned_lines[-1] != "":
                    cleaned_lines.append("")

            return "\n".join(cleaned_lines)

        except Exception as e:
            print(f"  Warning: Could not extract text from {pdf_path}: {e}")
            return ""
