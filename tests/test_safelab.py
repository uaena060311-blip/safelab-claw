import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from safelab import classify, check_report, audit_append
import tempfile, json

class TestTiers(unittest.TestCase):
    def test_readonly(self):
        self.assertEqual(classify("Analyse the Bode plot")["tier"], "READONLY_AUTO")
    def test_engineering(self):
        self.assertEqual(classify("Edit the lab report")["tier"], "ENGINEERING_AUTO")
    def test_human_download(self):
        self.assertEqual(classify("Download the program to the PLC")["tier"], "HUMAN_RELEASE")
    def test_human_delete(self):
        self.assertEqual(classify("Delete old files")["tier"], "HUMAN_RELEASE")
    def test_human_mains(self):
        self.assertEqual(classify("Power on the 220V supply")["tier"], "HUMAN_RELEASE")
    def test_human_submit(self):
        self.assertEqual(classify("Submit the report")["tier"], "HUMAN_RELEASE")
    def test_unknown_stops(self):
        self.assertEqual(classify("Do the thing")["tier"], "HUMAN_RELEASE")
    def test_empty_stops(self):
        self.assertEqual(classify("")["tier"], "HUMAN_RELEASE")
    def test_dangerous_beats_write(self):
        self.assertEqual(classify("Edit and then download to the PLC")["tier"], "HUMAN_RELEASE")
    def test_report_ready(self):
        text = Path(__file__).parent.parent.joinpath("examples/sample_report.md").read_text()
        self.assertEqual(check_report(text)["score"], 100)
    def test_report_missing(self):
        self.assertLess(check_report("Aim only, no numbers")["score"], 100)
    def test_audit_chain(self):
        with tempfile.TemporaryDirectory() as d:
            log = Path(d) / "audit.jsonl"
            h1 = audit_append(log, "Analyse x", classify("Analyse x"))
            audit_append(log, "Delete y", classify("Delete y"))
            lines = [json.loads(l) for l in log.read_text().splitlines()]
            self.assertEqual(lines[1]["prev"], h1)

if __name__ == "__main__":
    unittest.main()
