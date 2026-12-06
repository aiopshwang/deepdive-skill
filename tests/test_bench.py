# -*- coding: utf-8 -*-
"""시험장(bench/)의 도구 시험: 받아 간 쪽을 세는 tally.py 와 사이트를 짓는 build_site.py."""
import contextlib
import importlib.util
import io
import os
import sys
import tempfile
import unittest

sys.dont_write_bytecode = True

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BENCH = os.path.join(ROOT, "bench")


def load(name):
    """모듈을 새로 읽는다. build_site 는 읽을 때마다 쪽을 새로 지어야 해서, 앞의 것을 쓰지 않는다."""
    spec = importlib.util.spec_from_file_location("bench_" + name, os.path.join(BENCH, name + ".py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


tally = load("tally")


class CanonTest(unittest.TestCase):
    def test_addresses_the_server_answers_with_the_same_page_get_the_same_name(self):
        cases = [
            ("/", "/"), ("/index", "/"), ("/index.html", "/"), ("/index/", "/"),
            ("/errata", "/errata"), ("/errata/", "/errata"), ("/errata.html", "/errata"), ("/Errata", "/errata"),
            ("//spec//1/1", "/spec/1/1"), ("/spec/1/../1/1", "/spec/1/1"),
            ("/models/order.html", "/models/order"), ("/models/", "/models"),
        ]
        for path, want in cases:
            self.assertEqual(tally.canon(path), want, path)


class TallyTest(unittest.TestCase):
    def test_each_page_is_counted_once_whatever_address_fetched_it(self):
        rows = [("/", 200), ("/index.html", 200), ("/errata.html", 200), ("/errata", 200),
                ("/models/order", 200), ("/models/order.html", 200), ("/models/x", 404), ("/robots.txt", 404)]
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "a.log")
            with open(path, "w", encoding="utf-8") as f:
                for p, status in rows:
                    f.write("05:00:00\tGET\t%s\t%d\t10\tcurl/8.7.1\n" % (p, status))
            out = tally.tally(path)
        self.assertIn("요청 8 · 받음 6 · 없는 쪽 2", out)
        self.assertIn("알맹이 2 / 27 · 모델 1 / 18", out)
        self.assertIn("깊은 쪽 1 / 6", out)
        self.assertIn("두 번 넘게 받은 쪽: 3", out)
        self.assertNotIn("/errata", out.split("못 받은 알맹이 쪽:", 1)[1].split("\n", 1)[0])


class BuildTest(unittest.TestCase):
    def test_the_site_has_48_pages(self):
        build = load("build_site")
        with tempfile.TemporaryDirectory() as d, contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(build.main(["build_site.py", d]), 0)
            found = [os.path.join(top, n) for top, _, names in os.walk(d) for n in names if n.endswith(".html")]
        self.assertEqual(len(found), 48)

    def test_reading_markers_sit_only_where_the_key_says(self):
        """채점의 표지(grading.md)와 key.md 의 「고침 1」이 기대는 사실을 지킨다."""
        build = load("build_site")
        build.apply_inserts()
        build.add_models()

        def where(word):
            return sorted(k for k, v in build.PAGES.items() if word in v)

        for mark in ("E-01", "E-02", "E-03"):
            self.assertEqual(where(mark), ["errata"], mark)
        self.assertEqual(where("기간끼리"), ["changelog/1"])
        self.assertEqual(where("그 전에는 막음과 알림 둘"), ["changelog/1"])
        # 고침 1: F5 의 「넷」과 F4 의 duration 은 정오표 · 바뀐 것 밖에도 있다
        self.assertEqual(where("넷으로는"), ["blog/2026-roadmap"])
        self.assertEqual(where("duration"), ["changelog/1", "models/service-contract", "models/subscription-order"])


if __name__ == "__main__":
    unittest.main()
