import os
import sys

try:
    from markdown_pdf import MarkdownPdf, Section
except ImportError:
    print("Failed to import markdown_pdf. Please ensure it is installed.")
    sys.exit(1)

def generate():
    md_file = "Serenity_Interview_Guide.md"
    pdf_file = "Serenity_Interview_Guide.pdf"
    
    if not os.path.exists(md_file):
        print(f"Error: {md_file} not found.")
        sys.exit(1)
        
    with open(md_file, "r", encoding="utf-8") as f:
        md_text = f.read()
        
    pdf = MarkdownPdf(toc_level=2)
    pdf.add_section(Section(md_text))
    pdf.meta["title"] = "Serenity Interview Guide"
    pdf.meta["author"] = "Serenity Architecture Team"
    pdf.save(pdf_file)
    print(f"Successfully generated {pdf_file}")

if __name__ == "__main__":
    generate()
