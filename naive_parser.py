import fitz  # PyMuPDF
import json
import os
from pathlib import Path

def parse_pdf(file_path):
    doc = fitz.open(file_path)
    text = ""
    for page in doc:
        text += page.get_text()
    return text

def convert_to_md(text, filename):
    return f"# {filename} Content\n\n{text}"

def convert_to_json(text, filename):
    return {
        "filename": filename,
        "content": text,
        "length": len(text)
    }

def find_pdfs(root_dir):
    pdfs = []
    for path in Path(root_dir).rglob('*.pdf'):
        pdfs.append(path)
    return pdfs

def main():
    folders = ['courtorders', 'courtorders1']
    output_dir = Path('output')
    output_dir.mkdir(exist_ok=True)

    for folder in folders:
        if not Path(folder).exists():
            print(f"Skipping missing folder: {folder}")
            continue
        pdfs = sorted(find_pdfs(folder))
        for pdf_path in pdfs:
            filename = pdf_path.stem
            print(f"Naive parsing: {folder}/{filename}")
            text = parse_pdf(str(pdf_path))
            md_content = convert_to_md(text, filename)
            json_content = convert_to_json(text, filename)

            md_file = output_dir / f"{folder}_{filename}.md"
            json_file = output_dir / f"{folder}_{filename}.json"

            with open(md_file, 'w', encoding='utf-8') as f:
                f.write(md_content)
            with open(json_file, 'w', encoding='utf-8') as f:
                json.dump(json_content, f, indent=2)

if __name__ == "__main__":
    main()