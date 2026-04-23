import fitz  # PyMuPDF
import docx
import json
import os

INPUT_FILE = "sample.pdf"   # ✅ fixed path
OUTPUT_MD = "output/output.md"
OUTPUT_JSON = "output/output.json"

def parse_pdf(file_path):
    doc = fitz.open(file_path)
    text = ""

    for page in doc:
        text += page.get_text()

    return text


def parse_docx(file_path):
    doc = docx.Document(file_path)
    text = "\n".join([para.text for para in doc.paragraphs])
    return text


def convert_to_md(text):
    return f"# Document Content\n\n{text}"


def convert_to_json(text):
    return {
        "content": text,
        "length": len(text)
    }


def main():
    if INPUT_FILE.endswith(".pdf"):
        text = parse_pdf(INPUT_FILE)
    elif INPUT_FILE.endswith(".docx"):
        text = parse_docx(INPUT_FILE)
    else:
        with open(INPUT_FILE, "r", encoding="utf-8") as f:
            text = f.read()

    md_content = convert_to_md(text)
    json_content = convert_to_json(text)

    os.makedirs("output", exist_ok=True)

    with open(OUTPUT_MD, "w", encoding="utf-8") as f:
        f.write(md_content)

    with open(OUTPUT_JSON, "w", encoding="utf-8") as f:
        json.dump(json_content, f, indent=4)

    print("✅ Parsing complete! Check output folder.")


if __name__ == "__main__":
    main()