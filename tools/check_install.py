"""Install one built wheel offline and exercise the CLI outside the source tree."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import venv
from zipfile import ZipFile


ROOT = Path(__file__).resolve().parents[1]


def check(wheel):
    with ZipFile(wheel) as archive:
        modules = {name for name in archive.namelist() if ".dist-info/" not in name}
        if modules != {"labreview.py", "labreview_html.py"}:
            raise ValueError(f"Unexpected wheel contents: {modules}")

    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        venv.EnvBuilder(with_pip=True).create(folder / "env")
        windows = os.name == "nt"
        scripts = folder / "env" / ("Scripts" if windows else "bin")
        python = scripts / ("python.exe" if windows else "python")
        cli = scripts / ("labreview.exe" if windows else "labreview")
        env = {k: v for k, v in os.environ.items() if k not in {"PYTHONHOME", "PYTHONPATH"}}

        def run(*command):
            return subprocess.check_output(command, cwd=folder, env=env, text=True)

        run(python, "-I", "-m", "pip", "--isolated", "install", "--no-index",
            "--no-deps", "--no-cache-dir", wheel)
        run(python, "-I", "-m", "pip", "--isolated", "check")
        version = run(python, "-I", "-c",
                      "from importlib.metadata import version; print(version('labreview'))").strip()
        if run(cli, "--version").strip() != f"labreview {version}":
            raise ValueError("CLI version differs from package metadata")
        example = ROOT / "examples"
        plain = json.loads(run(cli, example))
        flags = json.loads(run(cli, example, "--check-units"))
        if flags.pop("unit_checks")["counts"]["review"] != 6 or flags != plain:
            raise ValueError("Installed study checks failed")
        if plain["counts"]["total"] != 14:
            raise ValueError("Unexpected number of example changes")
        page = folder / "report.html"
        run(cli, example, "--check-units", "--html", page)
        if page.read_text(encoding="utf-8").count("<tr data-links=") != 22:
            raise ValueError("Incomplete HTML report")
        print(f"Verified LabReview {version} on Python {sys.version.split()[0]}")


if __name__ == "__main__":
    check(Path(sys.argv[1]).resolve())
