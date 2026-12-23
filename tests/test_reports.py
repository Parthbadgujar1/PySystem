import csv
import io
import json
import tempfile
import unittest
from pathlib import Path

from services.report_generator import as_csv, save_reports


class ReportTests(unittest.TestCase):
    def test_nested_fields_and_spreadsheet_text(self):
        lines = as_csv({"processes": [{"name": "=2+2"}, {"name": "a,b"}]})
        rows = list(csv.reader(io.StringIO(lines)))
        self.assertEqual(rows[1], ["processes[0].name", "'=2+2"])
        self.assertEqual(rows[2], ["processes[1].name", "a,b"])

    def test_overwrite_and_unicode(self):
        with tempfile.TemporaryDirectory() as temp:
            save_reports({"old": True}, temp)
            data = {"system": {"hostname": "संगणक"}}
            first, second = save_reports(data, temp)
            self.assertEqual(json.loads(Path(first).read_text(encoding="utf8")), data)
            self.assertIn("system.hostname", Path(second).read_text(encoding="utf8"))
            self.assertEqual(len(list(Path(temp).iterdir())), 2)
