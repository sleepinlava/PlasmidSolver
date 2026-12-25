"""Check project-owned paths and names without starting the pipeline."""

import re
import shlex
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT_DIRS = {"bin", "examples", "tests", "tools"}
WORKFLOW_DIRS = {"lib", "modules", "subworkflows", "tests"}
ENTRY_POINTS = {"main.nf"}
SNAKE_CASE = r"[a-z][a-z0-9]*(?:_[a-z0-9]+)*"
UPSTREAM = (
    "modules/nf-core/",
    "tests/nf-test/upstream/",
    "tests/nf-test/prerequisites/",
)
IDENTITY_FILES = {
    ".md",
    ".Rmd",
    ".R",
    ".nf",
    ".config",
    ".py",
    ".sh",
    ".pl",
    ".groovy",
    ".hcl",
    ".toml",
    ".yml",
    ".yaml",
    ".test",
    ".html",
}


def repository_files():
    """Include new files during local review and skip deleted paths and symlinks."""
    if not (ROOT / ".git").exists():
        # A downloaded source archive has no Git index or ignored local files.
        for path in ROOT.rglob("*"):
            if not path.is_symlink() and path.is_file():
                yield path.relative_to(ROOT).as_posix()
        return
    listing = subprocess.check_output(
        ["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard"],
        cwd=ROOT,
    )
    for name in listing.decode().split("\0"):
        path = ROOT / name
        if name and not path.is_symlink() and path.is_file():
            yield name


class RepositoryLayoutTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.files = set(repository_files())

    def test_runtime_scripts(self):
        """Require a workflow reference and an explicit Docker entry for every helper."""
        runtime_dirs = {"modules", "subworkflows", "lib", "conf", "assets"}
        frontier = {
            name for name in self.files
            if name in ENTRY_POINTS | {"nextflow.config"}
            or (name.partition("/")[0] in runtime_dirs and "/tests/" not in name
                and Path(name).suffix in {".nf", ".config", ".Rmd", ".groovy"})
        }
        scripts = {name for name in self.files if name.startswith("bin/")}
        self.assertTrue(scripts)
        for name in scripts:
            self.assertRegex(name, rf"^bin/{SNAKE_CASE}\.(?:py|pl|R)$")

        reachable = set()
        while frontier:
            source = "\n".join((ROOT / name).read_text() for name in frontier)
            frontier = {
                name for name in scripts - reachable
                if re.search(r"(?<![\w.-])" + re.escape(Path(name).name) + r"(?![\w.-])", source)
            }
            reachable.update(frontier)
        self.assertEqual(scripts, reachable, "Move standalone tools out of bin/")
        rules = (ROOT / ".dockerignore").read_text().splitlines()
        self.assertEqual({line[1:] for line in rules if line.startswith("!bin/")}, scripts)

    def test_docker_build_inputs(self):
        """Check literal inputs even if a deleted path disappears from git ls-files."""
        required = ENTRY_POINTS | {"nextflow.config", "modules.json", "docker-bake.hcl"}
        self.assertFalse(required - self.files, sorted(required - self.files))
        bake = (ROOT / "docker-bake.hcl").read_text()
        recipes = set(re.findall(r'\bfile\s*=\s*"([^"]+)"', bake))
        self.assertIn("Dockerfile", recipes)
        for recipe in sorted(recipes):
            self.assertIn(recipe, self.files)
            for line in (ROOT / recipe).read_text().splitlines():
                if not line.lstrip().startswith(("COPY ", "ADD ")):
                    continue
                tokens = shlex.split(line)
                if any(token.startswith("--from=") for token in tokens):
                    continue
                for source in tokens[1:-1]:
                    if source.startswith("--"):
                        continue
                    with self.subTest(recipe=recipe, source=source):
                        if source.endswith("/"):
                            self.assertTrue(any(f.startswith(source) for f in self.files))
                        else:
                            self.assertIn(source, self.files, f"Missing input {source}")

    def test_source_locations_and_names(self):
        for name in sorted(self.files):
            if name.startswith(UPSTREAM):
                continue
            path = Path(name)
            folder = path.parts[0]
            with self.subTest(path=name):
                if path.suffix in {".py", ".R", ".sh", ".pl"}:
                    self.assertIn(folder, SCRIPT_DIRS)
                    self.assertRegex(path.stem, rf"^{SNAKE_CASE}$")
                    if path.name.startswith("test_"):
                        self.assertEqual(folder, "tests")
                elif path.suffix == ".nf":
                    if name not in ENTRY_POINTS:
                        self.assertIn(folder, WORKFLOW_DIRS)
                    self.assertRegex(path.stem, rf"^{SNAKE_CASE}$")
                    if folder == "modules":
                        self.assertEqual(len(path.parts), 3)
                        self.assertRegex(path.parts[1], rf"^{SNAKE_CASE}$")
                    if folder != "tests":
                        symbols = re.findall(
                            r"^\s*(?:process|workflow)\s+(\w+)\s*\{",
                            (ROOT / path).read_text(),
                            re.MULTILINE,
                        )
                        for symbol in symbols:
                            self.assertRegex(symbol, r"^[A-Z][A-Z0-9_]*$")
                elif path.suffix == ".groovy":
                    self.assertEqual(folder, "lib")
                    self.assertRegex(path.stem, r"^[A-Z][A-Za-z0-9]*$")
                elif name.endswith(".nf.test"):
                    self.assertTrue(name.startswith("tests/nf-test/"))
                    self.assertRegex(path.name, r"^[a-z][a-z0-9-]*\.nf\.test$")
                elif folder == "modules" and path.suffix in {".yaml", ".yml"}:
                    self.fail("Put project environment definitions in envs/")
                elif folder == "docs" and path.suffix == ".md":
                    self.assertRegex(
                        path.name, r"^(?:README|[a-z0-9-]+)(?:\.zh-CN)?\.md$"
                    )

    def test_project_identity(self):
        for name in ("README.md", "README.zh-CN.md"):
            self.assertEqual(
                (ROOT / name).read_text().splitlines()[0], "# PlasmidSolver"
            )
        config = (ROOT / "nextflow.config").read_text()
        self.assertRegex(config, r"manifest\s*\{\s*name\s*=\s*'PlasmidSolver'")
        for name in sorted(self.files):
            if name.startswith(UPSTREAM):
                continue
            if name in {
                "tests/test_repository_layout.py",
                "CHANGELOG.md",
                "CHANGELOG.zh-CN.md",
            }:
                continue
            path = Path(name)
            if path.suffix not in IDENTITY_FILES and not path.name.startswith(
                "Dockerfile"
            ):
                continue
            with self.subTest(path=name):
                text = (ROOT / name).read_text()
                if name in {"conf/test.config", "tests/nf-test/env.sh"}:
                    text = text.replace("AUTOPLASM_", "")
                if re.search(r"autoplasm", text, re.IGNORECASE):
                    self.fail(
                        "Use PlasmidSolver or its documented package and variable prefixes"
                    )
                if name.startswith("tests/") and re.search(
                    r"/(?:home|Users)/[\w.-]+/", text
                ):
                    self.fail(
                        "Resolve local paths from the checkout or user environment"
                    )

    def test_environment_names_and_paths(self):
        for name in sorted(self.files):
            if name.startswith("envs/") and name.endswith(".yml"):
                stem = Path(name).stem
                self.assertRegex(stem, rf"^{SNAKE_CASE}$", name)
                if stem != "gplas2":  # Preserve the upstream environment name.
                    expected = "plasmidsolver-" + stem.replace("_", "-")
                    self.assertIn(
                        f"name: {expected}",
                        (ROOT / name).read_text().splitlines(),
                        name,
                    )
            if (
                not name.startswith("modules/")
                or name.startswith(UPSTREAM)
                or not name.endswith(".nf")
            ):
                continue
            source = (ROOT / name).read_text()
            for env in re.findall(r'conda\s+"[^"]*/envs/([^"]+)"', source):
                self.assertIn(f"envs/{env}", self.files, name)

    def test_docker_image_names(self):
        bake = (ROOT / "docker-bake.hcl").read_text()
        tags = set(re.findall(r'\btag\s*=\s*"([^"]+)"', bake))
        self.assertIn("plasmidsolver:local", tags)
        sources = [ROOT / "nextflow.config", *(ROOT / "modules").glob("*/*.nf")]
        task_tags = set()
        for source in sources:
            task_tags.update(
                re.findall(r"plasmidsolver-[\w-]+:[\w.-]+", source.read_text())
            )
        self.assertEqual(tags - {"plasmidsolver:local"}, task_tags)
        for name in (
            "containers/README.md",
            "containers/README.zh-CN.md",
            "tests/docker/smoke.sh",
        ):
            text = (ROOT / name).read_text()
            for tag in tags:
                self.assertIn(tag, text, name)


if __name__ == "__main__":
    unittest.main()
