import tempfile
import unittest
from pathlib import Path

import pymupdf

from src.pdf_editor import replace_pdf_text


class ReplacementTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.input = Path(temp.name) / "source.pdf"
        self.output = Path(temp.name) / "result.pdf"
        with pymupdf.open() as doc:
            for _ in range(3):
                page = doc.new_page()
                page.insert_text((36, 48), "草稿定稿", fontname="china-s")
                page.insert_text((36, 72), "AB-CD")
            doc.save(self.input)

    def test_swaps_and_deletes_from_original_text_on_selected_pages(self):
        rules = {"草稿": "定稿", "定稿": "草稿", "AB": ""}
        counts = replace_pdf_text(self.input, self.output, rules, page_range=[0, 2])
        self.assertEqual(counts, dict.fromkeys(rules, 2))
        with pymupdf.open(self.output) as result:
            for i in [0, 2]:
                page = result[i]
                self.assertLess(page.search_for("定稿")[0].x0, page.search_for("草稿")[0].x0)
                self.assertNotIn("AB", page.get_text())
                self.assertIn("-CD", page.get_text())
            self.assertIn("草稿定稿", result[1].get_text())
            self.assertIn("AB-CD", result[1].get_text())

    def test_conflicting_rules_leave_no_partial_file(self):
        with self.assertRaises(ValueError):
            replace_pdf_text(self.input, self.output, {"AB": "X", "B": "Y"})
        self.assertFalse(self.output.exists())

    def test_existing_output_is_preserved(self):
        self.output.write_bytes(b"existing")
        with self.assertRaises(FileExistsError):
            replace_pdf_text(self.input, self.output, {"AB": "XY"})
        self.assertEqual(self.output.read_bytes(), b"existing")
