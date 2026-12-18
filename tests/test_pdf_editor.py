import json
import subprocess
import sys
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
        counts = replace_pdf_text(self.input, self.output, rules, page_range=[0, 2], verify=True)
        self.assertEqual(counts, dict.fromkeys(rules, 2))
        with pymupdf.open(self.output) as result:
            for i in [0, 2]:
                page = result[i]
                self.assertLess(page.search_for("定稿")[0].x0, page.search_for("草稿")[0].x0)
                self.assertNotIn("AB", page.get_text())
                self.assertIn("-CD", page.get_text())
            self.assertIn("草稿定稿", result[1].get_text())
            self.assertIn("AB-CD", result[1].get_text())

    def test_cli_preserves_email_style_and_checks_first_page(self):
        with pymupdf.open() as doc:
            for _ in range(2):
                page = doc.new_page()
                page.insert_text((36, 72), "previous@example.com", fontsize=9.5,
                                 color=(82 / 255, 97 / 255, 107 / 255))
            doc.save(self.input)
        script = Path(__file__).resolve().parents[1] / "src" / "pdf_editor.py"
        command = [sys.executable, script, self.input, self.output,
                   "--replace", '{"previous@example.com":"new@example.com"}',
                   "--pages", "1", "1", "--once"]
        output = subprocess.check_output(command, text=True)
        self.assertEqual(json.loads(output), {"previous@example.com": 1})
        with pymupdf.open(self.output) as doc:
            span = doc[0].get_text("dict")["blocks"][0]["lines"][0]["spans"][0]
            self.assertEqual(span["text"], "new@example.com")
            self.assertEqual(span["font"], "Helvetica")
            self.assertAlmostEqual(span["size"], 9.5)
            self.assertEqual(span["color"], 0x52616B)
            self.assertEqual(span["origin"], (36, 72))
            self.assertIn("previous@example.com", doc[1].get_text())

    def test_once_rejects_zero_and_multiple_hits_before_publishing(self):
        for term in ("missing", "AB"):
            with self.subTest(term=term), self.assertRaises(ValueError):
                replace_pdf_text(self.input, self.output, {term: "X"}, once=True)
            self.assertFalse(self.output.exists())

    def test_verification_rejects_unsupported_glyphs(self):
        with self.assertRaisesRegex(ValueError, "verification failed"):
            replace_pdf_text(self.input, self.output, {"AB": "中文"}, font_name="helv", verify=True)
        self.assertFalse(self.output.exists())

    def test_conflicting_rules_leave_no_partial_file(self):
        with self.assertRaises(ValueError):
            replace_pdf_text(self.input, self.output, {"AB": "X", "B": "Y"})
        self.assertFalse(self.output.exists())

    def test_existing_output_is_preserved(self):
        self.output.write_bytes(b"existing")
        with self.assertRaises(FileExistsError):
            replace_pdf_text(self.input, self.output, {"AB": "XY"})
        self.assertEqual(self.output.read_bytes(), b"existing")
