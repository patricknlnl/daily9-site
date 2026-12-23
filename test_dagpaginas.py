import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(HERE, "dagpaginas.py")
DAG = "2026-12-12"
TICKER = "Vandaag: drie nieuwe AI-verhalen"


def maak_site(video="https://www.youtube.com/watch?v=abc123", items=None, beeld_pad=""):
    if items is None:
        items = [
            {
                "slug": "a-een",
                "soort": "hoofd",
                "titel": "Eerste verhaal",
                "samenvatting": "Samenvatting een.",
                "bron": "Bron Een",
                "url": "https://example.com/een",
                "beeld": beeld_pad,
            },
            {
                "slug": "b-twee",
                "soort": "breaking",
                "titel": "Tweede verhaal",
                "samenvatting": "Samenvatting twee.",
                "bron": "Bron Twee",
                "url": "https://example.com/twee",
                "beeld": "",
            },
            {
                "slug": "c-drie",
                "soort": "kop",
                "titel": "Derde verhaal",
                "samenvatting": "Samenvatting drie.",
                "bron": "Bron Drie",
                "url": "https://example.com/drie",
                "beeld": "",
            },
        ]
    return {"dag": DAG, "video": video, "ticker": TICKER, "items": items}


class DagpaginasTest(unittest.TestCase):
    def setUp(self):
        self.werk = tempfile.mkdtemp(prefix="dagpaginas_")
        self.uit = os.path.join(self.werk, "uit")
        os.makedirs(self.uit)

    def tearDown(self):
        shutil.rmtree(self.werk, ignore_errors=True)

    def draai(self, site):
        site_pad = os.path.join(self.werk, "site.json")
        with open(site_pad, "w", encoding="utf-8") as f:
            json.dump(site, f, ensure_ascii=False)
        res = subprocess.run(
            [sys.executable, SCRIPT, site_pad, "--uit", self.uit],
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=60,
        )
        self.assertEqual(res.returncode, 0, msg=f"stderr: {res.stderr}")
        return res

    def lees(self, *delen):
        with open(os.path.join(self.uit, *delen), encoding="utf-8") as f:
            return f.read()

    def test_normaal_drie_items_met_video(self):
        self.draai(maak_site())
        dagmap = os.path.join(self.uit, DAG)
        for slug in ("a-een", "b-twee", "c-drie"):
            pagina = self.lees(DAG, slug, "index.html")
            self.assertIn("youtube-nocookie.com/embed/abc123", pagina)
            self.assertIn("<iframe", pagina)
        self.assertTrue(os.path.isfile(os.path.join(dagmap, "index.html")))

        pagina = self.lees(DAG, "a-een", "index.html")
        self.assertIn("Eerste verhaal", pagina)
        self.assertIn("Samenvatting een.", pagina)
        self.assertIn("https://example.com/een", pagina)
        self.assertIn("Bron Een", pagina)
        self.assertIn(f"/{DAG}/", pagina)
        self.assertIn("https://tokensaver.ai", pagina)
        self.assertIn("Eerste verhaal", self.titel_van(pagina))
        self.assertIn("Daily 9 AM", self.titel_van(pagina))

    def titel_van(self, html):
        start = html.find("<title>")
        eind = html.find("</title>")
        self.assertNotEqual(start, -1, "geen <title> gevonden")
        return html[start:eind]

    def test_lege_video_geeft_geen_iframe(self):
        self.draai(maak_site(video=""))
        pagina = self.lees(DAG, "a-een", "index.html")
        self.assertNotIn("<iframe", pagina)
        self.assertNotIn("youtube-nocookie.com", pagina)

    def test_script_in_titel_wordt_ge_escaped(self):
        items = [
            {
                "slug": "x-gevaar",
                "soort": "hoofd",
                "titel": "<script>alert(1)</script> & co",
                "samenvatting": "Test.",
                "bron": "Bron",
                "url": "https://example.com/x",
                "beeld": "",
            }
        ]
        self.draai(maak_site(items=items))
        pagina = self.lees(DAG, "x-gevaar", "index.html")
        self.assertNotIn("<script>", pagina)
        self.assertNotIn("<script>alert(1)</script>", pagina)
        self.assertIn("&lt;script&gt;", pagina)
        self.assertIn("&amp;", pagina)
        dagpagina = self.lees(DAG, "index.html")
        self.assertNotIn("<script>alert(1)</script>", dagpagina)

    def test_beeld_wordt_gekopieerd(self):
        bron_jpg = os.path.join(self.werk, "plaatje.jpg")
        inhoud = b"\xff\xd8\xff\xe0fake"
        with open(bron_jpg, "wb") as f:
            f.write(inhoud)
        items = [
            {
                "slug": "p-plaat",
                "soort": "hoofd",
                "titel": "Met plaatje",
                "samenvatting": "Met beeld.",
                "bron": "Bron",
                "url": "https://example.com/p",
                "beeld": bron_jpg,
            }
        ]
        self.draai(maak_site(items=items))
        kopie = os.path.join(self.uit, DAG, "p-plaat", "beeld.jpg")
        self.assertTrue(os.path.isfile(kopie), "beeld.jpg ontbreekt naast de pagina")
        with open(kopie, "rb") as f:
            self.assertEqual(f.read(), inhoud)

    def test_oudere_dag_verdringt_nieuwere_niet_van_de_voorpagina(self):
        nieuw = dict(maak_site(), dag="2026-12-14")
        self.draai(nieuw)
        self.draai(maak_site())                          # 12 december, ouder
        self.assertIn('"2026-12-14"', self.lees("vandaag.js"))
        self.draai(dict(maak_site(), dag="2026-12-15"))
        self.assertIn('"2026-12-15"', self.lees("vandaag.js"))

    def test_vandaag_js_is_geldige_json(self):
        self.draai(maak_site())
        js = self.lees("vandaag.js")
        self.assertTrue(js.startswith("window.TODAY"), js[:40])
        body = js[len("window.TODAY"):].strip()
        if body.startswith("="):
            body = body[1:].strip()
        if body.endswith(";"):
            body = body[:-1].strip()
        data = json.loads(body)
        self.assertEqual(data["dag"], DAG)
        self.assertEqual(data["ticker"], TICKER)
        self.assertEqual(len(data["items"]), 3)
        hrefs = [it["href"] for it in data["items"]]
        for slug in ("a-een", "b-twee", "c-drie"):
            self.assertIn(f"/{DAG}/{slug}/", hrefs)

    def test_dagpagina_bevat_ticker_en_links_breaking_eerst(self):
        self.draai(maak_site())
        dagpagina = self.lees(DAG, "index.html")
        self.assertIn(TICKER, dagpagina)
        for slug in ("a-een", "b-twee", "c-drie"):
            self.assertIn(f'href="/{DAG}/{slug}/"', dagpagina)
        breaking = dagpagina.find(f'href="/{DAG}/b-twee/"')
        hoofd = dagpagina.find(f'href="/{DAG}/a-een/"')
        self.assertLess(breaking, hoofd, "breaking-item moet vóór de andere staan")


class TestNieuwsteInvoer(unittest.TestCase):
    def test_vindt_publiceer_map_en_nieuwste_dag(self):
        import pathlib
        sys.path.insert(0, HERE)
        import dagpaginas
        werk = pathlib.Path(tempfile.mkdtemp(prefix="dagpaginas_"))
        oud = dagpaginas.NIEUWS_DAG
        try:
            for rel in ("2026-12-12/publiceer", "2026-12-13/publiceer",
                        "2026-12-11", "proef-ronde36/publiceer"):
                (werk / rel).mkdir(parents=True)
                (werk / rel / "site.json").write_text("{}", encoding="utf-8")
            dagpaginas.NIEUWS_DAG = werk
            self.assertEqual(dagpaginas.newest_input(),
                             werk / "2026-12-13" / "publiceer" / "site.json")
        finally:
            dagpaginas.NIEUWS_DAG = oud
            shutil.rmtree(werk, ignore_errors=True)


if __name__ == "__main__":
    unittest.main()
