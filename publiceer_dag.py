#!/usr/bin/env python3
"""Build the Daily 9 AM day pages and, optionally, publish them to git.

Usage: python publiceer_dag.py [site.json] [--repo DIR] [--push]

Without --push: build the day pages into the repo and show their git status.
Nothing is committed and no git write command runs.
With --push: check the repo, pull --rebase, run the tests, build, commit and push.
"""
import argparse
import importlib.util
import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ALLOWED_DIRTY = "style.css"  # the only tracked file that may have local changes
GENERATED = "vandaag.js"  # gemaakt door dagpaginas.py; bij --push terug naar HEAD voor de pull
EXTRA_PATHS = ["vandaag.js", "style.css"]


class PublishError(Exception):
    """A failed step. The message is shown to the user in Dutch."""


def run(args, cwd, what):
    """Run a command in cwd and return its stdout; raise PublishError on failure."""
    try:
        result = subprocess.run(args, cwd=cwd, capture_output=True, text=True,
                                encoding="utf-8", errors="replace")
    except OSError as exc:
        raise PublishError(f"{what} kon niet worden gestart: {exc}")
    if result.returncode != 0:
        detail = (result.stderr or result.stdout).strip()
        raise PublishError(f"{what} is mislukt (code {result.returncode}).\n{detail}")
    return result.stdout


def read_day(repo, site):
    """Return the day (the "dag" field) of the given site.json, or of the newest one."""
    if site is None:
        # Let dagpaginas.py choose the newest site.json, the same way it does itself.
        spec = importlib.util.spec_from_file_location("dagpaginas", repo / "dagpaginas.py")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        try:
            site = module.newest_input()
        except SystemExit:
            raise PublishError("geen nieuwste site.json gevonden (zie de melding hierboven)")
    try:
        data = json.loads(Path(site).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise PublishError(f"kan {site} niet lezen: {exc}")
    dag = data.get("dag", "")
    if not dag:
        raise PublishError(f"{site} heeft geen veld 'dag'")
    return dag


def dirty_tracked(repo):
    """Return tracked files with uncommitted changes, except style.css."""
    names = set()
    for args in (["diff", "--name-only"], ["diff", "--cached", "--name-only"]):
        out = run(["git", *args], repo, "git diff")
        names.update(line.strip() for line in out.splitlines() if line.strip())
    return sorted(name for name in names if name != ALLOWED_DIRTY)


def build(repo, site):
    """Run dagpaginas.py with the repo as output folder."""
    cmd = [sys.executable, str(repo / "dagpaginas.py")]
    if site is not None:
        cmd.append(str(site))
    cmd += ["--uit", str(repo)]
    print(run(cmd, repo, "dagpaginas.py").strip())


def _publiceer(repo, site, push):
    repo = Path(repo).resolve()
    site = Path(site).resolve() if site else None
    dag = read_day(repo, site)
    day_paths = [dag, *EXTRA_PATHS]

    if push:
        dirty = dirty_tracked(repo)
        others = [name for name in dirty if name != GENERATED]
        if others:
            raise PublishError("er staan niet-gecommitte wijzigingen in gevolgde bestanden: "
                               + ", ".join(others) + ". Commit of zet die eerst opzij.")
        if GENERATED in dirty:
            # vandaag.js maakt dagpaginas.py opnieuw; de oude versie terug naar HEAD, build() maakt de nieuwe
            run(["git", "checkout", "HEAD", "--", GENERATED], repo, "git checkout vandaag.js")
        run(["git", "pull", "--rebase"], repo, "git pull --rebase")
        run([sys.executable, "-m", "unittest", "test_dagpaginas"], repo,
            "De tests (test_dagpaginas.py)")

    build(repo, site)

    if not push:
        status = run(["git", "status", "--short", "--", *day_paths], repo, "git status")
        print("Wijzigingen (niet gecommit):")
        print(status.rstrip() or "(geen wijzigingen)")
        print("Er is niets gecommit en niets naar GitHub gepusht. Gebruik --push om te publiceren.")
        return 0

    run(["git", "add", "--", *day_paths], repo, "git add")
    staged = run(["git", "diff", "--cached", "--name-only"], repo, "git diff --cached").strip()
    if not staged:
        print("Er zijn geen nieuwe wijzigingen voor de dagpagina's; er is niets gecommit.")
        return 0

    run(["git", "commit", "-m", f"Day pages {dag}"], repo, "git commit")
    run(["git", "push"], repo, "git push")
    print(f"Dagpagina's {dag} zijn gecommit en naar de remote gepusht.")
    return 0


def publiceer(repo, site=None, push=False):
    """Build the day pages and, with push=True, commit and push them. Returns an exit code."""
    try:
        return _publiceer(repo, site, push)
    except PublishError as exc:
        print(f"FOUT: {exc}", file=sys.stderr)
        return 1


def main():
    ap = argparse.ArgumentParser(description="Maak de dagpagina's en publiceer ze optioneel naar git.")
    ap.add_argument("site", nargs="?", help="site.json (standaard: de nieuwste via dagpaginas.py)")
    ap.add_argument("--repo", default=str(HERE), help="git-map van de site (standaard: deze map)")
    ap.add_argument("--push", action="store_true", help="commit en push de dagpagina's")
    a = ap.parse_args()
    return publiceer(a.repo, a.site, a.push)


if __name__ == "__main__":
    sys.exit(main())
