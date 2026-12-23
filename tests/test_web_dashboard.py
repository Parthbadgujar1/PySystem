import unittest

from streamlit.testing.v1 import AppTest

from utils.helpers import ROOT


class WebTests(unittest.TestCase):
    def test_overview_and_navigation(self):
        app = AppTest.from_file(str(ROOT / "dashboard/web_dashboard.py"), default_timeout=20).run()
        self.assertFalse(app.exception)
        self.assertEqual(len(app.metric), 4)
        app.toggle[0].set_value(False).run()
        for name in ("Hardware", "Processes", "Reports", "Overview"):
            app.segmented_control[0].set_value(name).run()
            self.assertFalse(app.exception)
            if name == "Hardware":
                self.assertTrue(app.dataframe)
            if name == "Processes":
                app.radio[0].set_value("Memory").run()
                self.assertFalse(app.exception)
            if name == "Reports":
                self.assertEqual(len(app.get("download_button")), 2)
