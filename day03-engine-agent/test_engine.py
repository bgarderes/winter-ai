"""Free tests (no API calls): the formulas, and the agent loop with a fake Claude.
Run:  python -m unittest -v"""

import contextlib
import io
import json
import unittest
from types import SimpleNamespace

import engine_math as em
from agent import FUNCTIONS, TOOLS, run_agent, run_tool


class MathTests(unittest.TestCase):
    """Expected values were worked out by hand for the VW 1.8: 81 -> 82 mm bore, 86.4 mm stroke, 10.0:1."""

    def test_displacement(self):
        self.assertAlmostEqual(em.displacement(81, 86.4, 4)["total_cc"], 1780.9, places=1)
        self.assertAlmostEqual(em.displacement(82, 86.4, 4)["total_cc"], 1825.1, places=1)

    def test_overbore_raises_compression(self):
        clearance = em.clearance_volume(81, 86.4, 10.0)["clearance_volume_cc"]
        self.assertAlmostEqual(clearance, 49.47, places=2)
        self.assertAlmostEqual(em.compression_ratio(81, 86.4, clearance)["compression_ratio"], 10.0)
        self.assertAlmostEqual(em.compression_ratio(82, 86.4, clearance)["compression_ratio"], 10.224, places=3)

    def test_efficiency_speed_and_change(self):
        self.assertAlmostEqual(em.otto_efficiency(10.0)["efficiency_percent"], 60.19, places=2)
        self.assertAlmostEqual(em.mean_piston_speed(86.4, 6000)["mean_piston_speed_m_per_s"], 17.28)
        self.assertEqual(em.percent_change(100, 90), {"difference": -10, "percent": -10.0})

    def test_impossible_inputs_are_rejected(self):
        for function, inputs in [
            (em.displacement, (0, 86.4, 4)),
            (em.displacement, (float("nan"), 86.4, 4)),
            (em.clearance_volume, (81, 86.4, 1)),  # a ratio of 1 means no compression at all
            (em.compression_ratio, (81, 86.4, -5)),
            (em.otto_efficiency, (10, 1)),
            (em.mean_piston_speed, (86.4, -100)),
            (em.percent_change, (0, 5)),
        ]:
            with self.subTest(function.__name__, inputs=inputs), self.assertRaises(ValueError):
                function(*inputs)


class ToolTests(unittest.TestCase):
    def test_schemas_match_the_functions(self):
        for tool in TOOLS:
            function = FUNCTIONS[tool["name"]]
            names = function.__code__.co_varnames[:function.__code__.co_argcount]
            self.assertEqual(set(tool["input_schema"]["properties"]), set(names), tool["name"])

    def test_problems_become_error_results(self):
        for name, tool_input in [("delete_files", {}), ("displacement", {"bore_mm": 81}),
                                 ("otto_efficiency", {"compression_ratio": 0.5})]:
            with self.subTest(name):
                self.assertTrue(run_tool(name, tool_input)[1])


# --- A fake Claude: it plays back scripted replies and records what the loop sent ---

def call(call_id, name, **tool_input):
    return SimpleNamespace(type="tool_use", id=call_id, name=name, input=tool_input)


def reply(stop_reason, *blocks):
    return SimpleNamespace(stop_reason=stop_reason, content=list(blocks),
                           usage=SimpleNamespace(input_tokens=10, output_tokens=5))


DONE = reply("end_turn", SimpleNamespace(type="text", text="done"))


class FakeClient:
    def __init__(self, *replies):
        self.replies = list(replies)
        self.requests = []
        self.messages = self  # so that client.messages.create(...) works

    def create(self, **request):
        self.requests.append({**request, "messages": list(request["messages"])})
        return self.replies.pop(0)


class LoopTests(unittest.TestCase):
    def ask(self, client, **options):
        self.trace = io.StringIO()
        with contextlib.redirect_stdout(self.trace):
            return run_agent(client, "question", "fake-model", **options)

    def test_runs_tools_until_claude_is_done(self):
        first = reply("tool_use", call("a", "displacement", bore_mm=81, stroke_mm=86.4, cylinders=4),
                      call("b", "displacement", bore_mm=82, stroke_mm=86.4, cylinders=4))
        second = reply("tool_use", call("c", "percent_change", old=1780.9, new=1825.1))
        client = FakeClient(first, second, DONE)
        self.assertEqual(self.ask(client), "done")

        sent = client.requests[1]["messages"]
        self.assertEqual([m["role"] for m in sent], ["user", "assistant", "user"])
        self.assertIs(sent[1]["content"], first.content)  # Claude's reply goes back unchanged
        results = sent[2]["content"]  # two calls, both answered in one message
        self.assertEqual([r["tool_use_id"] for r in results], ["a", "b"])
        self.assertAlmostEqual(json.loads(results[1]["content"])["total_cc"], 1825.1, places=1)
        self.assertEqual(len(client.requests[2]["messages"]), 5)
        self.assertIn("percent_change(old=1780.9, new=1825.1)", self.trace.getvalue())

    def test_tool_error_goes_back_to_claude(self):
        client = FakeClient(reply("tool_use", call("a", "mean_piston_speed", stroke_mm=86.4, rpm=-1)), DONE)
        self.assertEqual(self.ask(client), "done")
        result = client.requests[1]["messages"][-1]["content"][0]
        self.assertTrue(result["is_error"])
        self.assertIn("rpm must be a positive number", result["content"])

    def test_cut_off_reply_runs_no_tools(self):
        cut_off = reply("max_tokens", call("a", "displacement", bore_mm=81, stroke_mm=86.4, cylinders=4))
        with self.assertRaisesRegex(RuntimeError, "max_tokens"):
            self.ask(FakeClient(cut_off))
        self.assertNotIn("[tool]", self.trace.getvalue())

    def test_iteration_limit_stops_an_endless_loop(self):
        client = FakeClient(*[reply("tool_use", call("a", "percent_change", old=1, new=2))] * 5)
        with self.assertRaisesRegex(RuntimeError, "after 3 rounds"):
            self.ask(client, max_iterations=3)
        self.assertEqual(len(client.requests), 3)

    def test_no_tools_mode_sends_no_tools(self):
        client = FakeClient(DONE)
        self.ask(client, use_tools=False)
        self.assertNotIn("tools", client.requests[0])
        self.assertNotIn("Use the tools", client.requests[0]["system"])


if __name__ == "__main__":
    unittest.main()
