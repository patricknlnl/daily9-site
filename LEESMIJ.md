# daily9.am

Statische website voor Daily 9 AM, op GitHub Pages (repo patricknlnl/daily9-site). Geen build-stap.

- `index.html`, `style.css`: de pagina.
- `data.js`: met de hand: nieuws als reserve, de leaderboards zonder automatische bron (Artificial Analysis, Arena), en losse afleveringen.
- `auto.js`: automatisch, elke dag door `bijwerken.py` via GitHub Actions (`.github/workflows/bijwerken.yml`). Niet met de hand aanpassen.
- `instellingen.json`: `youtube_kanaal` = de kanaal-id van Daily 9 AM (begint met UC). Daarmee komen nieuwe filmpjes en hun bronnen vanzelf op de site.

Bronnen: YouTube-feed van het kanaal; Epoch AI (benchmark_data.zip) voor Epoch Capabilities Index, ARC-AGI-2, Humanity's Last Exam en SWE-bench Verified; Hugging Face API voor trending.

Let op: GitHub zet auto.js elke dag bij. Eerst `git pull` voordat je hier iets aanpast en pusht.
