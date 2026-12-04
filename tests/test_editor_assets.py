"""Editor-only packaging checks; no claim of HTTP or browser integration."""
import json
import unittest
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

class Assets(HTMLParser):
    def __init__(self):
        super().__init__()
        self.scripts = []
        self.styles = []
        self.ids = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "script" and "src" in attrs:
            self.scripts.append(attrs["src"])
        if tag == "link" and attrs.get("rel") == "stylesheet":
            self.styles.append(attrs["href"])
        if "id" in attrs:
            self.ids.append(attrs["id"])

class EditorAssetTests(unittest.TestCase):
    def test_html_assets_exist(self):
        parser = Assets()
        parser.feed((ROOT / "index.html").read_text(encoding="utf-8"))
        self.assertEqual(len(parser.scripts), 11)
        self.assertEqual(len(parser.styles), 1)
        for asset in parser.scripts + parser.styles:
            self.assertTrue((ROOT / asset).is_file(), asset)

    def test_required_controls(self):
        parser = Assets()
        parser.feed((ROOT / "index.html").read_text(encoding="utf-8"))
        self.assertEqual(len(parser.ids), len(set(parser.ids)))
        for element in ("diagram", "load-button", "add-node-button", "add-edge-button", "cancel-button", "node-dialog", "node-form"):
            self.assertIn(element, parser.ids)

    def test_example_graphs(self):
        raw, laid = [json.loads((ROOT / "data" / name).read_text(encoding="utf-8")) for name in ("api_example.json", "api_layout_result.json")]
        self.assertEqual(raw["layoutStatus"], "unlaid")
        self.assertEqual(laid["layoutStatus"], "auto")
        for key in ("nodes", "edges", "lanes"):
            self.assertEqual({item["id"] for item in raw[key]}, {item["id"] for item in laid[key]})
        for node in laid["nodes"]:
            for key in ("x", "y", "width", "height"):
                self.assertIsInstance(node[key], (int, float))
        for edge in laid["edges"]:
            self.assertIn("sourcePort", edge)
            self.assertIn("targetPort", edge)
            self.assertIsInstance(edge["waypoints"], list)

    def test_server_source_compiles(self):
        compile((ROOT / "server.py").read_text(encoding="utf-8"), "server.py", "exec")
