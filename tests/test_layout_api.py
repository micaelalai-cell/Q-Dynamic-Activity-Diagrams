"""Run: python -m unittest -v test_layout_api"""
import copy
import json
import unittest
from layout_api import auto_layout
from stress_test import cases
from edge_router import check_routes
from metrics import measure_layout


def graph_for(nodes, edges, lanes, membership):
    return {
        "diagramId": "test", "layoutStatus": "unlaid",
        "lanes": [{"id": l, "name": l} for l in lanes],
        "nodes": [{"id": n, "laneId": membership[n], "type": "action"} for n in nodes],
        "edges": [{"id": f"e{i}", "source": u, "target": v, "custom": "preserve"}
                  for i, (u, v) in enumerate(edges)],
    }


class LayoutAPITests(unittest.TestCase):
    def check_result(self, original, result):
        self.assertEqual(result["layoutStatus"], "auto")
        self.assertEqual([n["id"] for n in original["nodes"]], [n["id"] for n in result["nodes"]])
        self.assertEqual({l["id"] for l in original["lanes"]}, {l["id"] for l in result["lanes"]})
        self.assertEqual([l["order"] for l in result["lanes"]], list(range(len(result["lanes"]))))
        boxes = {n["id"]: n for n in result["nodes"]}
        lanes = {l["id"]: l for l in result["lanes"]}
        for a, b in zip(original["nodes"], result["nodes"]):
            for k, v in a.items():
                if k not in ("x", "y"):
                    self.assertEqual(v, b[k])
            if lanes:
                l = lanes[b["laneId"]]
                self.assertLessEqual(l["x"], b["x"])
                self.assertLessEqual(b["x"]+b["width"], l["x"]+l["width"]+1e-7)
                self.assertLessEqual(l["y"]+36, b["y"])
                self.assertLessEqual(b["y"]+b["height"], l["y"]+l["height"]+1e-7)
        self.assertEqual(len(original["edges"]), len(result["edges"]))
        routes, pairs = [], []
        for a,b in zip(original["edges"],result["edges"]):
            for k,v in a.items():
                if k not in ("sourcePort","targetPort","waypoints","isBackEdge"):
                    self.assertEqual(v,b[k])
            pairs.append((b["source"],b["target"]))
            routes.append([(p["x"],p["y"]) for p in [b["sourcePort"],*b["waypoints"],b["targetPort"]]])
        check_routes(boxes,pairs,routes)
        m = measure_layout(boxes,routes)
        self.assertEqual(m,result["layoutMetrics"])
        self.assertEqual(m["node_overlaps"],0)
        self.assertEqual(m["node_penetrations"],0)
        self.assertEqual(result,json.loads(json.dumps(result,allow_nan=False)))

    def test_existing_ten_cases(self):
        for name,nodes,edges,lanes,membership,_ in cases():
            with self.subTest(case=name):
                g = graph_for(nodes,edges,lanes,membership)
                original = copy.deepcopy(g)
                out = auto_layout(g,mode="quality")
                self.check_result(original,out)
                self.assertEqual(g,original)

    def test_variable_sizes_and_long_edge(self):
        g=graph_for("ABCD",[("A","B"),("B","C"),("C","D"),("A","D")],
                    ["L1","L2"],dict(A="L1",B="L2",C="L1",D="L2"))
        for n, (w,h) in zip(g["nodes"],[(160,60),(80,90),(135,55),(190,72)]):
            n.update(width=w,height=h)
        self.check_result(g,auto_layout(g,"quality"))

    def test_modes_and_determinism(self):
        g=graph_for("ABC",[("A","B"),("A","C")],["L"],dict(A="L",B="L",C="L"))
        for mode in ("fast","balanced","quality"):
            with self.subTest(mode=mode):
                a=auto_layout(g,mode)
                self.check_result(g,a)
                self.assertEqual(a,auto_layout(g,mode))

    def test_saved_layout_guard(self):
        g=graph_for("AB",[("A","B")],["L"],dict(A="L",B="L"))
        a=auto_layout(g)
        a["layoutStatus"]="manual"
        with self.assertRaisesRegex(ValueError,"Existing layout"):
            auto_layout(a)
        self.check_result(g,auto_layout(a,force=True))
        g["nodes"][0].update(x=0,y=0)
        with self.assertRaisesRegex(ValueError,"Existing layout"):
            auto_layout(g)

    def test_laneless_and_empty(self):
        g=graph_for("AB",[("A","B")],[],dict(A=None,B=None))
        a=auto_layout(g)
        self.check_result(g,a)
        self.assertEqual(a["lanes"],[])
        self.assertNotIn("__internal_unpartitioned__",json.dumps(a))
        for lanes in ([],["empty"]):
            g=graph_for([],[],lanes,{})
            self.check_result(g,auto_layout(g))

    def test_validation(self):
        g=graph_for("AB",[("A","B")],["L"],dict(A="L",B="L"))
        for mutate in (
            lambda x:x["nodes"].append(copy.deepcopy(x["nodes"][0])),
            lambda x:x["edges"].append(copy.deepcopy(x["edges"][0])),
            lambda x:x["lanes"].append(copy.deepcopy(x["lanes"][0])),
            lambda x:x["nodes"][0].update(laneId="missing"),
            lambda x:x["nodes"][0].update(width=-1),
            lambda x:x["nodes"][0].update(height=float("nan")),
            lambda x:x["edges"][0].update(target="missing"),
            lambda x:x.update(layoutStatus="unknown"),
        ):
            bad=copy.deepcopy(g); mutate(bad)
            with self.assertRaises(ValueError):
                auto_layout(bad)
        with self.assertRaises(ValueError):
            auto_layout(g,"unknown")


if __name__=="__main__":
    unittest.main()
