"""Replace literal, single-line text in horizontal PDF text layers."""

import argparse
from collections import Counter
from dataclasses import dataclass
import json
from pathlib import Path
from tempfile import TemporaryDirectory

import pymupdf


@dataclass
class Edit:
    term: str
    box: pymupdf.Rect
    origin: tuple
    size: float
    color: int
    flags: int
    cuts: list


def _text_lines(page):
    flags = pymupdf.TEXTFLAGS_RAWDICT & ~pymupdf.TEXT_PRESERVE_IMAGES
    for block in page.get_text("rawdict", flags=flags)["blocks"]:
        for line in block.get("lines", []):
            glyphs = [(ch, span) for span in line["spans"] for ch in span["chars"]]
            yield line, glyphs, "".join(ch["c"] for ch, _ in glyphs)


def _page_edits(page, rules):
    edits = []
    for line, glyphs, text in _text_lines(page):
        matches = []
        for term in rules:
            start = text.find(term)
            while start >= 0:
                end = start + len(term)
                matches.append((start, end, term))
                start = text.find(term, end)
        previous_end = 0
        for start, end, term in sorted(matches):
            if line["dir"] != (1, 0) or line["wmode"] != 0:
                raise ValueError(f"Page {page.number + 1} contains rotated or vertical text matching {term!r}")
            if start < previous_end:
                raise ValueError(f"Overlapping rules on page {page.number + 1} at {term!r}")
            previous_end = end
            if len(text) != len(glyphs):
                raise ValueError(f"Cannot map individual glyphs on page {page.number + 1}")
            cuts = []
            box = pymupdf.Rect(glyphs[start][0]["bbox"])
            for ch, _ in glyphs[start:end]:
                bounds = pymupdf.Rect(ch["bbox"])
                box |= bounds
                if not bounds.is_empty:
                    # A small interior hit removes the glyph while sparing adjacent rows.
                    center = (bounds.tl + bounds.br) / 2
                    cuts.append(pymupdf.Rect((bounds.tl + center) / 2, (bounds.br + center) / 2))
            first, span = glyphs[start]
            edits.append(Edit(term, box, first["origin"], span["size"],
                              span["color"], span["flags"], cuts))
    return edits


def _fallback_font(text, flags):
    if not text.isascii():
        return "china-s"
    if flags & pymupdf.TEXT_FONT_MONOSPACED:
        regular, italic, bold, bold_italic = "cour", "coit", "cobo", "cobi"
    else:
        regular, italic, bold, bold_italic = "helv", "heit", "hebo", "hebi"
    if flags & pymupdf.TEXT_FONT_BOLD:
        return bold_italic if flags & pymupdf.TEXT_FONT_ITALIC else bold
    return italic if flags & pymupdf.TEXT_FONT_ITALIC else regular


def _visible_chars(text):
    return Counter(c for c in text if not c.isspace())


def _verify_result(path, checks, rules):
    # Insertion changes extraction order. Check the page's character counts and
    # the replacement strings at their baselines, including swaps and repeats.
    with pymupdf.open(path) as doc:
        for index, (expected, edits) in checks.items():
            page = doc[index]
            if _visible_chars(page.get_text()) != expected:
                raise ValueError(f"Character verification failed on page {index + 1}. Check neighboring text and glyphs.")
            # Replacement values may overlap each other or appear elsewhere on the page.
            lines = list(_text_lines(page))
            for edit in edits:
                value = rules[edit.term]
                if value and not _at_origin(lines, value, edit.origin):
                    raise ValueError(f"Replacement missing at the expected position on page {index + 1}")


def _at_origin(lines, value, origin):
    for _, glyphs, text in lines:
        offset = text.find(value)
        while offset >= 0:
            x, y = glyphs[offset][0]["origin"]
            if abs(x - origin[0]) < 0.1 and abs(y - origin[1]) < 0.1:
                return True
            offset = text.find(value, offset + 1)
    return False


def replace_pdf_text(input_path, output_path, replace_map, page_range=None,
                     font_name="china-s", text_color=(0, 0, 0), *, verify=False, once=False):
    """Use None for automatic font or color. page_range selects zero-based pages.

    Return counts per literal rule. once requires one hit per rule and enables verification.
    """
    output = Path(output_path)
    if output.exists() or output.is_symlink():
        raise FileExistsError(f"Choose a new output path. Already exists: {output}")
    if not isinstance(replace_map, dict) or not replace_map:
        raise ValueError("Provide at least one replacement rule")
    for term, value in replace_map.items():
        if (not isinstance(term, str) or not term or not isinstance(value, str)
                or any(c in term + value for c in "\r\n\t")):
            raise ValueError("Use single-line strings and nonempty search terms")
    counts = Counter(dict.fromkeys(replace_map, 0))
    checks = {}
    with pymupdf.open(input_path) as doc:
        if not doc.is_pdf or doc.needs_pass:
            raise ValueError("Provide a PDF that opens without a password")
        pages = range(len(doc)) if page_range is None else sorted(set(page_range))
        for i in pages:
            if not isinstance(i, int) or not 0 <= i < len(doc):
                raise ValueError(f"Page index out of range (zero-based): {i}")
            page = doc[i]
            edits = _page_edits(page, replace_map)
            if not edits:
                continue
            if any(page.annots(types=[pymupdf.PDF_ANNOT_REDACT])):
                raise ValueError(f"Page {i + 1} already has pending redactions")
            if verify or once:
                expected = _visible_chars(page.get_text())
                for edit in edits:
                    expected.subtract(_visible_chars(edit.term))
                    expected.update(_visible_chars(replace_map[edit.term]))
                checks[i] = (+expected, edits)
            for edit in edits:
                for cut in edit.cuts:
                    page.add_redact_annot(cut, fill=False, cross_out=False)
            page.apply_redactions(images=0, graphics=0)
            for edit in edits:
                value = replace_map[edit.term]
                if value:
                    font = font_name or _fallback_font(value, edit.flags)
                    color = pymupdf.sRGB_to_pdf(edit.color) if text_color is None else text_color
                    width = pymupdf.get_text_length(value, fontname=font, fontsize=1)
                    size = min(edit.size, edit.box.width / width) if width else edit.size
                    page.insert_text(edit.origin, value, fontsize=size, fontname=font, color=color)
                counts[edit.term] += 1
        if once and any(n != 1 for n in counts.values()):
            raise ValueError(f"Expected one match per rule, found {dict(counts)}")
        if verify and not any(counts.values()):
            raise ValueError("No matches on the selected pages")
        with TemporaryDirectory(dir=output.parent) as temp:
            result = Path(temp) / "result.pdf"
            doc.save(result, garbage=4, deflate=True)
            if checks:
                _verify_result(result, checks, replace_map)
            # Publish a complete file and fail if a concurrent writer claimed the name.
            output.hardlink_to(result)
    return dict(counts)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input")
    parser.add_argument("output")
    parser.add_argument("--replace", required=True, metavar="JSON", help='Example: \'{"Draft":"Final"}\'')
    parser.add_argument("--pages", nargs=2, type=int, metavar=("FIRST", "LAST"), help="Inclusive page range, starting at 1")
    parser.add_argument("--verify", action="store_true", help="Check characters and positions. Fail if nothing matches.")
    parser.add_argument("--once", action="store_true", help="Require one match per rule and verify the result")
    args = parser.parse_args()
    pages = None
    if args.pages:
        first, last = args.pages
        if not 1 <= first <= last:
            parser.error("--pages requires 1 <= FIRST <= LAST")
        pages = range(first - 1, last)
    try:
        counts = replace_pdf_text(args.input, args.output, json.loads(args.replace), pages,
                                  font_name=None, text_color=None, verify=args.verify, once=args.once)
    except (ValueError, OSError, RuntimeError) as exc:
        parser.exit(1, f"{exc}\n")
    print(json.dumps(counts, ensure_ascii=False))


if __name__ == "__main__":
    main()
