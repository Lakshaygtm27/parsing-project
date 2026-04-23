import fitz
import json
import os
from pathlib import Path
try:
    from docling.document_converter import DocumentConverter
    from docling.datamodel.base_models import InputFormat
except ImportError:
    DocumentConverter = None
    InputFormat = None


def convert_to_md(sections, filename, fallback=False):
    header = f"# {filename} Content"
    if fallback:
        header += "\\n\\n*Note: docling layout parsing failed; text extracted with fallback naive parser.*"
    content = header + "\\n\\n"
    for section in sections:
        content += f"{section}\\n\\n"
    return content


def convert_to_json(sections, filename, metadata=None):
    data = {
        "filename": filename,
        "sections": sections,
        "metadata": metadata or {}
    }
    return data


def find_pdfs(root_dir):
    pdfs = []
    for path in Path(root_dir).rglob('*.pdf'):
        pdfs.append(path)
    return pdfs


def extract_sections(conv_res):
    doc = getattr(conv_res, "document", None)
    sections = []
    for t in getattr(doc, "texts", []):
        text = getattr(t, "text", "") or ""
        if text.strip():
            sections.append(text.strip())
    return sections


def get_error_messages(conv_res):
    messages = []
    for err in getattr(conv_res, "errors", []) or []:
        if hasattr(err, "dict"):
            try:
                err_data = err.dict()
            except Exception:
                err_data = str(err)
        else:
            err_data = str(err)
        messages.append(err_data)
    return messages


def parse_with_docling(conv, file_path):
    parse_metadata = {"errors": [], "page_fallback": False}

    conv_res = conv.convert(file_path, raises_on_error=False)
    sections = extract_sections(conv_res)
    parse_metadata["errors"].extend(get_error_messages(conv_res))

    if sections:
        return sections, parse_metadata

    parse_metadata["page_fallback"] = True
    with fitz.open(file_path) as doc:
        total_pages = len(doc)

    page_sections = []
    for page_number in range(1, total_pages + 1):
        try:
            conv_res = conv.convert(file_path, raises_on_error=False, page_range=(page_number, page_number))
            page_texts = extract_sections(conv_res)
            if page_texts:
                page_sections.extend(page_texts)
            page_errors = get_error_messages(conv_res)
            if page_errors:
                parse_metadata["errors"].append({"page": page_number, "errors": page_errors})
        except Exception as exc:
            parse_metadata["errors"].append({"page": page_number, "exception": str(exc)})

    return page_sections, parse_metadata


def parse_with_naive(file_path):
    sections = []
    with fitz.open(file_path) as doc:
        for page in doc:
            text = page.get_text().strip()
            if text:
                sections.append(text)
    return sections


def main():
    if DocumentConverter is None:
        print("Docling not available")
        return

    folders = ["courtorders", "courtorders1"]
    output_dir = Path("output")
    output_dir.mkdir(exist_ok=True)

    converter_args = {}
    if InputFormat is not None:
        converter_args["allowed_formats"] = [InputFormat.PDF]
    converter = DocumentConverter(**converter_args)

    pdfs_seen = 0
    for folder in folders:
        if not Path(folder).exists():
            print(f"Skipping missing folder: {folder}")
            continue

        pdfs = sorted(find_pdfs(folder))
        for pdf_path in pdfs:
            pdfs_seen += 1
            filename = pdf_path.stem
            print(f"Docling parsing ({pdfs_seen}): {folder}/{filename}")

            try:
                sections, metadata = parse_with_docling(converter, str(pdf_path))
                fallback = False
                if not sections:
                    print(f"No Docling text found for {pdf_path}. Falling back to naive extraction.")
                    sections = parse_with_naive(str(pdf_path))
                    metadata["fallback_used"] = True
                    fallback = True

                md_content = convert_to_md(sections, filename, fallback=fallback)
                json_content = convert_to_json(sections, filename, metadata)

                md_file = output_dir / f"{folder}_{filename}_docling.md"
                json_file = output_dir / f"{folder}_{filename}_docling.json"

                with open(md_file, "w", encoding="utf-8") as f:
                    f.write(md_content)
                with open(json_file, "w", encoding="utf-8") as f:
                    json.dump(json_content, f, indent=2, ensure_ascii=False)
            except Exception as e:
                print(f"Error parsing {pdf_path}: {e}")
                fallback_sections = parse_with_naive(str(pdf_path))
                json_content = convert_to_json(
                    fallback_sections,
                    filename,
                    {"errors": [str(e)], "fallback_used": True},
                )
                md_content = convert_to_md(fallback_sections, filename, fallback=True)

                md_file = output_dir / f"{folder}_{filename}_docling.md"
                json_file = output_dir / f"{folder}_{filename}_docling.json"
                with open(md_file, "w", encoding="utf-8") as f:
                    f.write(md_content)
                with open(json_file, "w", encoding="utf-8") as f:
                    json.dump(json_content, f, indent=2, ensure_ascii=False)

    print(f"Docling parsing finished. Output written to {output_dir.resolve()}")


if __name__ == "__main__":
    main()
