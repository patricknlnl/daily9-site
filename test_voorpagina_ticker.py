"""Tests voor de nieuwsticker op de voorpagina (index.html)."""
import json
import re
import shutil
import subprocess
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
HTML = (HERE / "index.html").read_text(encoding="utf-8")


def extract_function(src, name="renderTodayTicker"):
    """Haal de functie-declaratie uit de HTML (accolades tellen, geen accolades in strings)."""
    start = src.index(f"function {name}(")
    open_at = src.index("{", start)
    depth = 0
    for i in range(open_at, len(src)):
        if src[i] == "{":
            depth += 1
        elif src[i] == "}":
            depth -= 1
            if depth == 0:
                return src[start:i + 1]
    raise ValueError("functie niet afgesloten")


class VoorpaginaTickerStatic(unittest.TestCase):
    def test_vandaag_script_tag(self):
        self.assertIn('<script src="vandaag.js"></script>', HTML)

    def test_container_direct_na_header(self):
        self.assertRegex(HTML, r'</header>\s*<div id="today-ticker" hidden></div>')

    def test_functienaam_aanwezig(self):
        self.assertIn("function renderTodayTicker(today, now)", HTML)


@unittest.skipUnless(shutil.which("node"), "node staat niet op PATH")
class VoorpaginaTickerNode(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        fn = extract_function(HTML)
        script = fn + """
const now = new Date("2026-12-14T10:00:00Z");
const item = { titel: "<b>Grote</b> stap", href: "/2026-12-14/grote-stap/" };
const fresh = { dag: "2026-12-14", ticker: "Vandaag: <b>Grote</b> stap & meer", items: [item] };
const result = {
  fresh: renderTodayTicker(fresh, now),
  twoDays: renderTodayTicker(Object.assign({}, fresh, { dag: "2026-12-12" }), now),
  threeDays: renderTodayTicker(Object.assign({}, fresh, { dag: "2026-12-11" }), now),
  missing: renderTodayTicker(undefined, now),
  noTicker: renderTodayTicker({ dag: "2026-12-14", ticker: "", items: [] }, now),
};
console.log(JSON.stringify(result));
"""
        proc = subprocess.run(["node", "-"], input=script, capture_output=True, text=True, encoding="utf-8")
        if proc.returncode != 0:
            raise RuntimeError(proc.stderr)
        cls.res = json.loads(proc.stdout)

    def test_fresh_heeft_links_en_twee_kopieen(self):
        html = self.res["fresh"]
        self.assertIn('href="/2026-12-14/grote-stap/"', html)
        self.assertEqual(html.count('class="tick-copy"'), 2)
        self.assertEqual(html.count('class="tick-copy" aria-hidden="true"'), 1)
        self.assertEqual(html.count("&lt;b&gt;Grote&lt;/b&gt; stap"), 2)
        self.assertIn('<a class="today-link" href="/2026-12-14/">Today\'s news →</a>', html)

    def test_twee_dagen_oud_wordt_getoond(self):
        self.assertNotEqual(self.res["twoDays"], "")

    def test_drie_dagen_oud_is_leeg(self):
        self.assertEqual(self.res["threeDays"], "")

    def test_ontbrekend_today_is_leeg(self):
        self.assertEqual(self.res["missing"], "")

    def test_geen_ticker_is_leeg(self):
        self.assertEqual(self.res["noTicker"], "")

    def test_titel_met_b_wordt_ge_escaped(self):
        html = self.res["fresh"]
        self.assertNotIn("<b>", html)
        self.assertIn("&lt;b&gt;", html)


if __name__ == "__main__":
    unittest.main()
