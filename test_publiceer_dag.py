import os
import shutil
import stat
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
PUBLISH = os.path.join(HERE, "publiceer_dag.py")
SITE = os.path.join(HERE, "voorbeeld-site.json")
COPIED = ["dagpaginas.py", "test_dagpaginas.py", "style.css"]
DAG = "2026-12-12"  # the "dag" field of voorbeeld-site.json
ALLOWED = {"vandaag.js", "style.css"}


def git(cwd, *args):
    result = subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True,
                            encoding="utf-8", errors="replace")
    if result.returncode != 0:
        raise AssertionError(f"git {' '.join(args)} failed: {result.stderr}")
    return result.stdout


def _make_writable_and_retry(func, path, _exc):
    # Git marks object files read-only, which blocks deletion on Windows.
    os.chmod(path, stat.S_IWRITE)
    func(path)


class PublishTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="publiceer-test-")
        self.addCleanup(shutil.rmtree, self.tmp, onerror=_make_writable_and_retry)
        self.remote = os.path.join(self.tmp, "remote.git")
        self.clone = os.path.join(self.tmp, "clone")

        git(self.tmp, "init", "--bare", "-q", self.remote)
        git(self.remote, "symbolic-ref", "HEAD", "refs/heads/main")
        git(self.tmp, "clone", "-q", self.remote, self.clone)
        git(self.clone, "symbolic-ref", "HEAD", "refs/heads/main")
        git(self.clone, "config", "user.name", "Test")
        git(self.clone, "config", "user.email", "test@example.invalid")
        for name in COPIED:
            shutil.copyfile(os.path.join(HERE, name), os.path.join(self.clone, name))
        git(self.clone, "add", "--", *COPIED)
        git(self.clone, "commit", "-q", "-m", "Init")
        git(self.clone, "push", "-q", "-u", "origin", "main")

    def publish(self, *extra):
        return subprocess.run([sys.executable, PUBLISH, SITE, "--repo", self.clone, *extra],
                              capture_output=True, text=True, encoding="utf-8", errors="replace")

    def commits(self):
        return int(git(self.clone, "rev-list", "--count", "HEAD").strip())

    def test_without_push_commits_nothing(self):
        before = self.commits()
        result = self.publish()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.commits(), before)
        self.assertEqual(git(self.clone, "diff", "--cached", "--name-only").strip(), "")
        self.assertTrue(os.path.isfile(os.path.join(self.clone, DAG, "index.html")))
        self.assertIn("niets gecommit", result.stdout)

    def test_push_creates_one_commit_and_reaches_remote(self):
        before = self.commits()
        result = self.publish("--push")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.commits(), before + 1)
        self.assertEqual(git(self.clone, "log", "-1", "--format=%s").strip(), f"Day pages {DAG}")
        self.assertEqual(git(self.remote, "log", "-1", "--format=%s", "main").strip(),
                         f"Day pages {DAG}")
        files = git(self.clone, "show", "--name-only", "--format=", "HEAD").split()
        self.assertIn(f"{DAG}/index.html", files)
        self.assertIn("vandaag.js", files)
        for name in files:
            self.assertTrue(name.startswith(DAG + "/") or name in ALLOWED, name)

    def test_second_push_makes_no_commit(self):
        first = self.publish("--push")
        self.assertEqual(first.returncode, 0, first.stderr)
        before = self.commits()
        second = self.publish("--push")
        self.assertEqual(second.returncode, 0, second.stderr)
        self.assertEqual(self.commits(), before)
        self.assertIn("niets gecommit", second.stdout)

    def test_dirty_tracked_file_stops_without_commit(self):
        with open(os.path.join(self.clone, "dagpaginas.py"), "a", encoding="utf-8") as f:
            f.write("\n# local edit\n")
        before = self.commits()
        result = self.publish("--push")
        self.assertEqual(result.returncode, 1)
        self.assertEqual(self.commits(), before)
        self.assertIn("dagpaginas.py", result.stderr)

    def commit_vandaag(self):
        # vandaag.js staat in de repo zoals het na een eerdere uitgave is
        with open(os.path.join(self.clone, "vandaag.js"), "w", encoding="utf-8") as f:
            f.write("oud\n")
        git(self.clone, "add", "--", "vandaag.js")
        git(self.clone, "commit", "-q", "-m", "vandaag")
        git(self.clone, "push", "-q", "origin", "main")

    def test_changed_vandaag_js_does_not_block_push(self):
        self.commit_vandaag()
        with open(os.path.join(self.clone, "vandaag.js"), "w", encoding="utf-8") as f:
            f.write("lokaal gewijzigd\n")
        before = self.commits()
        result = self.publish("--push")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.commits(), before + 1)
        files = git(self.clone, "show", "--name-only", "--format=", "HEAD").split()
        self.assertIn("vandaag.js", files)
        with open(os.path.join(self.clone, "vandaag.js"), encoding="utf-8") as f:
            self.assertNotIn("lokaal gewijzigd", f.read())
        self.assertEqual(git(self.remote, "log", "-1", "--format=%s", "main").strip(), f"Day pages {DAG}")

    def test_vandaag_js_with_other_dirty_file_still_blocks(self):
        self.commit_vandaag()
        with open(os.path.join(self.clone, "vandaag.js"), "w", encoding="utf-8") as f:
            f.write("lokaal gewijzigd\n")
        with open(os.path.join(self.clone, "dagpaginas.py"), "a", encoding="utf-8") as f:
            f.write("\n# local edit\n")
        before = self.commits()
        result = self.publish("--push")
        self.assertEqual(result.returncode, 1)
        self.assertEqual(self.commits(), before)
        self.assertIn("dagpaginas.py", result.stderr)
        self.assertNotIn("vandaag.js", result.stderr)
        with open(os.path.join(self.clone, "vandaag.js"), encoding="utf-8") as f:
            self.assertEqual(f.read(), "lokaal gewijzigd\n")


if __name__ == "__main__":
    unittest.main()
