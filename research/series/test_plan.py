import json
import unittest
from pathlib import Path
from jsonschema import ValidationError
from research.series.plan import plan


def sample():
    return json.loads(Path(__file__).with_name("piloto.json").read_text(encoding="utf8"))


def batch(n):
    data = sample()
    episodes = data["episodes"]
    data["episodes"] = []
    for i in range(n):
        shots = [dict(s, action=f'{i} {s["action"]}') for s in episodes[i % 2]["shots"]]
        data["episodes"].append(dict(id=f"e{i}", shots=shots))
    return data


class TestPlan(unittest.TestCase):
    def setUp(self):
        self.data = sample()
        self.shots = self.data["episodes"][0]["shots"]

    def test_timeline(self):
        result = plan(self.data)
        self.assertEqual(result["frames"], 720)
        self.assertEqual([j["start_frame"] for j in result["jobs"]], [0,120,240]*2)
        self.assertTrue(all(j["pending"] for j in result["jobs"]))

    def test_mixed_cast(self):
        job = plan(self.data)["jobs"][0]
        self.assertEqual([a["origin"] for a in job["actors"]], ["synthetic", "licensed"])
        self.assertEqual(job["pending"], ["ines", "leo"])

    def test_actor_revision(self):
        before = plan(self.data)
        self.data["actors"][0]["face"] = "ines_v2"
        for a, b in zip(before["jobs"], plan(self.data)["jobs"]):
            self.assertEqual(a["fingerprint"] != b["fingerprint"], "ines" in a["shot"]["cast"])

    def test_unknown(self):
        self.shots[0]["cast"].append("otro")
        self.assertRaises(ValueError, plan, self.data)

    def test_speaker(self):
        self.shots[1]["speaker"] = "ines"
        self.assertRaises(ValueError, plan, self.data)

    def test_repeat(self):
        self.shots.append(dict(self.shots[0], id="nuevo", line="Otro texto"))
        self.assertRaises(ValueError, plan, self.data)

    def test_face(self):
        self.data["actors"][0]["face"] = "leo_v1"
        self.assertRaises(ValueError, plan, self.data)

    def test_extra(self):
        self.shots[0]["script"] = "x"
        self.assertRaises(ValidationError, plan, self.data)

    def test_batch(self):
        self.assertEqual(len(plan(batch(300))["jobs"]), 900)
