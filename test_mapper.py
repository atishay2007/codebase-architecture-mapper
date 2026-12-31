import tempfile
import unittest
from pathlib import Path

from mapper import build_dependency_graph, find_cycles, module_metrics, to_mermaid


class TestMapper(unittest.TestCase):
    def test_detects_circular_import(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "a.py").write_text("import b\n", encoding="utf-8")
            (root / "b.py").write_text("import a\n", encoding="utf-8")

            graph = build_dependency_graph(root)
            cycles = find_cycles(graph)
            self.assertEqual(len(cycles), 1)
            self.assertEqual(cycles[0], ["a", "b", "a"])

    def test_metrics_and_mermaid_output(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "main.py").write_text("import auth\nimport os\n", encoding="utf-8")
            (root / "auth.py").write_text("import hashlib\n", encoding="utf-8")

            graph = build_dependency_graph(root)
            self.assertEqual(graph, {"auth": [], "main": ["auth"]})
            self.assertEqual(find_cycles(graph), [])

            metrics = module_metrics(graph)
            self.assertEqual(metrics["main"], {"in": 0, "out": 1})
            self.assertEqual(metrics["auth"], {"in": 1, "out": 0})

            diagram = to_mermaid(graph)
            self.assertTrue(diagram.startswith("graph TD"))
            self.assertIn('main["main"] --> auth["auth"]', diagram)


if __name__ == "__main__":
    unittest.main()
