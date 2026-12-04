import copy
import json
import tempfile
import unittest
from pathlib import Path
from storage import save_diagram, load_diagram, validate_diagram

FIXTURE = Path(__file__).resolve().parents[1] / "fixtures" / "api_layout_result.json"

class StorageTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.base = json.loads(FIXTURE.read_text(encoding="utf-8"))

    def test_roundtrip_preserves_layout(self):
        original = copy.deepcopy(self.base)
        save_diagram(self.base, self.tmp.name)
        self.assertEqual(load_diagram("api-demo", self.tmp.name), original)
        self.assertEqual(self.base, original)

    def test_edit_and_new_elements_persist(self):
        diagram = copy.deepcopy(self.base)
        diagram["layoutStatus"] = "manual"
        diagram["nodes"][0]["x"] = 987.5
        diagram["edges"][0]["waypoints"].append({"x": 222.5, "y": 201})
        diagram["nodes"].append({"id":"NEW", "laneId":"User", "x": 23, "y": 540, "width":100, "height":40})
        diagram["edges"].append({"id":"NEW_EDGE", "source":"NEW", "target":"A", "waypoints":[]})
        diagram["lanes"][0]["order"], diagram["lanes"][1]["order"] = 1, 0
        diagram.pop("layoutMetrics", None)
        save_diagram(diagram, self.tmp.name)
        self.assertEqual(load_diagram("api-demo", self.tmp.name), diagram)

    def test_absent_file(self):
        self.assertIsNone(load_diagram("unknown", self.tmp.name))

    def test_invalid_graph_rejected(self):
        graph = copy.deepcopy(self.base)
        graph["edges"][0]["source"] = "NOT_FOUND"
        with self.assertRaises(ValueError):
            save_diagram(graph, self.tmp.name)

    def test_duplicate_node_rejected(self):
        graph = copy.deepcopy(self.base)
        graph["nodes"].append(copy.deepcopy(graph["nodes"][0]))
        with self.assertRaises(ValueError):
            validate_diagram(graph)

    def test_path_traversal_rejected(self):
        with self.assertRaises(ValueError):
            load_diagram("../../secret", self.tmp.name)

    def test_invalid_json_rejected(self):
        (Path(self.tmp.name) / "bad.json").write_text('{not-json', encoding='utf-8')
        with self.assertRaises(json.JSONDecodeError):
            load_diagram("bad", self.tmp.name)

    def test_unicode_and_extension_preserved(self):
        graph = copy.deepcopy(self.base)
        graph["nodes"][0]["label"] = "審核動作"
        graph["customExtension"] = {"processAlgebra": "i1 . i2"}
        save_diagram(graph, self.tmp.name)
        self.assertEqual(load_diagram("api-demo", self.tmp.name), graph)

if __name__ == '__main__':
    unittest.main()
