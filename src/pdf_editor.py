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
    cuts: list


def _page_edits(page, rules):
    edits = []
    blocks = page.get_text("rawdict", flags=pymupdf.TEXTFLAGS_RAWDICT & ~pymupdf.TEXT_PRESERVE_IMAGES)["blocks"]
    for block in blocks:
        for line in block.get("lines", []):
            glyphs = [(ch, span["size"]) for span in line["spans"] for ch in span["chars"]]
            text = "".join(ch["c"] for ch, _ in glyphs)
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
                    raise ValueError(f"第 {page.number + 1} 页命中旋转或竖排文字 {term!r}")
                if start < previous_end:
                    raise ValueError(f"第 {page.number + 1} 页存在重叠规则 {term!r}")
                previous_end = end
                if len(text) != len(glyphs):
                    raise ValueError(f"第 {page.number + 1} 页的字形无法逐字定位")
                cuts = []
                box = pymupdf.Rect(glyphs[start][0]["bbox"])
                for ch, _ in glyphs[start:end]:
                    bounds = pymupdf.Rect(ch["bbox"])
                    box |= bounds
                    if not bounds.is_empty:
                        # A small interior hit removes the glyph while sparing adjacent rows.
                        center = (bounds.tl + bounds.br) / 2
                        cuts.append(pymupdf.Rect((bounds.tl + center) / 2, (bounds.br + center) / 2))
                edits.append(Edit(term, box, glyphs[start][0]["origin"], glyphs[start][1], cuts))
    return edits


def replace_pdf_text(input_path, output_path, replace_map, page_range=None,
                     font_name="china-s", text_color=(0, 0, 0)):
    """Return counts per literal rule. page_range selects individual zero-based pages."""
    output = Path(output_path)
    if output.exists() or output.is_symlink():
        raise FileExistsError(f"请选择新的输出路径：{output}")
    if not isinstance(replace_map, dict) or not replace_map:
        raise ValueError("至少需要一条替换规则")
    for term, value in replace_map.items():
        if (not isinstance(term, str) or not term or not isinstance(value, str)
                or any(c in term + value for c in "\r\n\t")):
            raise ValueError("规则需使用单行字符串，查找词不能为空")
    counts = Counter(dict.fromkeys(replace_map, 0))
    with pymupdf.open(input_path) as doc:
        if not doc.is_pdf or doc.needs_pass:
            raise ValueError("请输入可直接打开的 PDF")
        pages = range(len(doc)) if page_range is None else sorted(set(page_range))
        for i in pages:
            if not isinstance(i, int) or not 0 <= i < len(doc):
                raise ValueError(f"页索引越界：{i}")
            page = doc[i]
            edits = _page_edits(page, replace_map)
            if not edits:
                continue
            if any(page.annots(types=[pymupdf.PDF_ANNOT_REDACT])):
                raise ValueError(f"第 {i + 1} 页已有待应用的删改标注")
            for edit in edits:
                for cut in edit.cuts:
                    page.add_redact_annot(cut, fill=False, cross_out=False)
            page.apply_redactions(images=0, graphics=0)
            for edit in edits:
                value = replace_map[edit.term]
                if value:
                    width = pymupdf.get_text_length(value, fontname=font_name, fontsize=1)
                    size = min(edit.size, edit.box.width / width) if width else edit.size
                    page.insert_text(edit.origin, value, fontsize=size, fontname=font_name, color=text_color)
                counts[edit.term] += 1
        with TemporaryDirectory(dir=output.parent) as temp:
            result = Path(temp) / "result.pdf"
            doc.save(result, garbage=4, deflate=True)
            # Publish a complete file and fail if a concurrent writer claimed the name.
            output.hardlink_to(result)
    return dict(counts)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input")
    parser.add_argument("output")
    parser.add_argument("--replace", required=True, metavar="JSON", help='例如：\'{"草稿":"定稿"}\'')
    parser.add_argument("--pages", nargs=2, type=int, metavar=("FIRST", "LAST"), help="连续页码，从 1 开始，含两端")
    args = parser.parse_args()
    pages = None
    if args.pages:
        first, last = args.pages
        if not 1 <= first <= last:
            parser.error("--pages 需要 1 ≤ FIRST ≤ LAST")
        pages = range(first - 1, last)
    try:
        counts = replace_pdf_text(args.input, args.output, json.loads(args.replace), pages)
    except (ValueError, OSError, RuntimeError) as exc:
        parser.exit(1, f"{exc}\n")
    print(json.dumps(counts, ensure_ascii=False))


if __name__ == "__main__":
    main()
