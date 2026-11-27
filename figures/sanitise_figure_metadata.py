"""Remove embedded personal metadata without changing figure content.

Publication attribution belongs in the accompanying text and licence files.
ODG drawing members and PNG image-data chunks are preserved byte for byte.
PDF page content is checked before and after cleaning at 144 dpi.
"""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
import struct
import tempfile
import zipfile

import fitz
from lxml import etree


PERSON_FIELDS = {"author", "artist", "creator", "initial-creator", "printed-by",
                 "contributor", "lastmodifiedby", "last-modified-by"}


def digest(data: bytes) -> str:
    return sha256(data).hexdigest()


def replace_bytes(path: Path, data: bytes) -> None:
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as stream:
        temporary = Path(stream.name)
        stream.write(data)
    try:
        temporary.replace(path)
    finally:
        temporary.unlink(missing_ok=True)


def clean_odg(path: Path) -> dict:
    before = path.read_bytes()
    with zipfile.ZipFile(path) as archive:
        entries = [(item, archive.read(item.filename)) for item in archive.infolist()]
    metadata = dict((item.filename, data) for item, data in entries).get("meta.xml")
    if metadata is None:
        return {"changed": False, "removed_fields": [], "drawing_members_unchanged": True}
    root = etree.fromstring(metadata)
    removed = []
    for node in list(root.iter()):
        if not isinstance(node.tag, str):
            continue
        local = etree.QName(node).localname.lower()
        custom_name = node.get("{urn:oasis:names:tc:opendocument:xmlns:meta:1.0}name", "").lower()
        if local in PERSON_FIELDS or (local == "user-defined" and custom_name in PERSON_FIELDS):
            removed.append(local if local != "user-defined" else custom_name)
            node.getparent().remove(node)
    if not removed:
        return {"changed": False, "removed_fields": [], "drawing_members_unchanged": True}
    replacement = etree.tostring(root, encoding="UTF-8", xml_declaration=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, suffix=".odg", delete=False) as stream:
        temporary = Path(stream.name)
    try:
        with zipfile.ZipFile(temporary, "w") as target:
            for item, data in entries:
                target.writestr(item, replacement if item.filename == "meta.xml" else data)
        with zipfile.ZipFile(temporary) as check:
            assert check.testzip() is None
            for item, data in entries:
                if item.filename != "meta.xml":
                    assert check.read(item.filename) == data, item.filename
        temporary.replace(path)
    finally:
        temporary.unlink(missing_ok=True)
    return {"changed": path.read_bytes() != before, "removed_fields": removed,
            "drawing_members_unchanged": True}


def pdf_pages(document) -> list:
    result = []
    for page in document:
        links = [{k: v for k, v in link.items() if k not in {"xref", "id"}}
                 for link in page.get_links()]
        pix = page.get_pixmap(dpi=144, colorspace=fitz.csRGB, alpha=False)
        result.append((tuple(page.rect), page.rotation, page.get_text(),
                       pix.width, pix.height, digest(pix.samples), repr(links)))
    return result


def clean_pdf(path: Path) -> dict:
    source = path.read_bytes()
    with fitz.open(path) as document:
        if document.is_form_pdf:
            raise ValueError("Figure PDF unexpectedly contains a form")
        before = pdf_pages(document)
        refs = [xref for xref in range(1, document.xref_length())
                if document.xref_get_key(xref, "Metadata")[0] != "null"]
        annotations = []
        annotation_xrefs = {item[0] for page in document for item in page.annot_xrefs()}
        for xref in range(1, document.xref_length()):
            if xref in annotation_xrefs or document.xref_get_key(xref, "Type") == ("name", "/Annot"):
                for key in ("T", "NM", "M", "CreationDate"):
                    if document.xref_get_key(xref, key)[0] != "null":
                        annotations.append((xref, key))
        dirty = (document.xref_get_key(-1, "Info")[0] != "null" or
                 bool(document.get_xml_metadata()) or bool(refs) or bool(annotations))
        if not dirty:
            return {"changed": False, "pages_verified": len(before),
                    "text_pixels_geometry_links_unchanged": True}
        document.set_metadata({})
        document.del_xml_metadata()
        for xref in refs:
            document.xref_set_key(xref, "Metadata", "null")
        for xref, key in annotations:
            document.xref_set_key(xref, key, "null")
        document.xref_set_key(-1, "Info", "null")
        data = document.tobytes(garbage=4, deflate=True, clean=False, no_new_id=True)
    with fitz.open(stream=data, filetype="pdf") as result:
        if before != pdf_pages(result):
            raise ValueError(f"PDF content changed during metadata cleaning: {path.name}")
        assert result.xref_get_key(-1, "Info")[0] == "null"
        assert not result.get_xml_metadata()
    replace_bytes(path, data)
    return {"changed": data != source, "pages_verified": len(before),
            "text_pixels_geometry_links_unchanged": True}


def png_chunks(data: bytes) -> list:
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError("Invalid PNG signature")
    result = []
    cursor = 8
    while cursor < len(data):
        length = struct.unpack(">I", data[cursor:cursor + 4])[0]
        kind = data[cursor + 4:cursor + 8]
        end = cursor + 12 + length
        if end > len(data):
            raise ValueError("Truncated PNG chunk")
        result.append((kind, data[cursor + 8:cursor + 8 + length], data[cursor:end]))
        cursor = end
    return result


def clean_png(path: Path) -> dict:
    source = path.read_bytes()
    chunks = png_chunks(source)
    removed, kept = [], []
    for kind, payload, entire in chunks:
        keyword = payload.split(b"\0", 1)[0].decode("latin-1").lower()
        if kind == b"eXIf":
            removed.append("exif")
        elif kind in (b"tEXt", b"zTXt", b"iTXt") and (
                keyword in PERSON_FIELDS or keyword == "xml:com.adobe.xmp"):
            removed.append(keyword)
        else:
            kept.append(entire)
    if removed:
        data = source[:8] + b"".join(kept)
        assert [x for x in chunks if x[0] == b"IDAT"] == [x for x in png_chunks(data) if x[0] == b"IDAT"]
        replace_bytes(path, data)
    return {"changed": bool(removed), "removed_fields": removed,
            "image_data_chunks_unchanged": True}


def check_svg(path: Path) -> dict:
    # These SVG creators identify the plotting software, not a person. Preserve
    # technical provenance and all accessible labels. Unexpected personal
    # creator fields fail closed for review instead of rewriting drawing XML.
    root = etree.fromstring(path.read_bytes())
    for node in root.iter():
        if not isinstance(node.tag, str):
            continue
        local = etree.QName(node).localname.lower()
        if local in PERSON_FIELDS:
            value = " ".join(node.itertext()).strip()
            if value and not re.fullmatch(r"Matplotlib(?:\s+v?\d+(?:\.\d+)*)?(?:,\s+https://matplotlib\.org/)?", value):
                raise ValueError(f"Unexpected personal SVG metadata in {path.name}")
    return {"changed": False, "software_creator_only": True}


def sanitise_tree(root: Path) -> list:
    handlers = {".odg": clean_odg, ".pdf": clean_pdf, ".png": clean_png, ".svg": check_svg}
    receipts = []
    for path in sorted(root.rglob("*")):
        if path.is_file() and path.suffix.lower() in handlers:
            before = digest(path.read_bytes())
            row = handlers[path.suffix.lower()](path)
            receipts.append({"file": str(path.relative_to(root)), "before_sha256": before,
                             "after_sha256": digest(path.read_bytes()), **row})
    return receipts


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("--report", type=Path, required=True)
    args = parser.parse_args()
    result = {"status": "PASS", "scope": "embedded figure metadata only",
              "files": sanitise_tree(args.root.resolve())}
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps({"status": "PASS", "files": len(result["files"]),
                      "changed": sum(x["changed"] for x in result["files"])}))


if __name__ == "__main__":
    main()
