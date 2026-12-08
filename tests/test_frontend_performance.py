import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


class FrontendPerformanceTests(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.html = (
            ROOT / "frontend" / "index.html"
        ).read_text(encoding="utf-8")

    def test_history_bounded(self):
        self.assertIn(
            "history.children.length>100", self.html
        )

    def test_hidden_window_polling(self):
        self.assertIn(
            "polling||document.hidden", self.html
        )

    def test_reduced_polling_frequency(self):
        self.assertIn("},120);", self.html)

    def test_adaptive_render_frequency(self):
        self.assertIn(
            "activeAudio?33:100", self.html
        )

    def test_adaptive_canvas_complexity(self):
        self.assertIn(
            "hardwareConcurrency<=4?71:101", self.html
        )

    def test_adaptive_pixel_density(self):
        self.assertIn(
            "hardwareConcurrency<=4?1:1.5", self.html
        )

    def test_cancelled_response_ignored(self):
        self.assertIn(
            "if(cancelled)return;", self.html
        )

    def test_startup_import_order(self):
        source = (
            ROOT / "desktop" / "app.py"
        ).read_text(encoding="utf-8")

        self.assertLess(
            source.index("import webview"),
            source.index("os.chdir(DATA_ROOT)"),
        )
