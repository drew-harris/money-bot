"""Build a standalone source explorer using the vendored Thermal editor grammar."""
from html import escape, unescape
import json
import os
from pathlib import Path
import posixpath
import re
from shutil import copyfile
from string import Template
from subprocess import check_output
import tarfile
from tempfile import TemporaryDirectory
from urllib.parse import quote


SITE = Path(__file__).resolve().parent
ROOT = SITE.parent
OUT = ROOT / "dist/site"
EDITOR = "editors/tree-sitter-thermal"


def run(*args, cwd=ROOT):
    return check_output(args, cwd=cwd, encoding="utf8")


def parser(tmp):
    # No pnpm install, compiler build, bot credentials or live database required.
    with tarfile.open(ROOT / "vendor/thermal-src.tar.gz") as archive:
        for name in ["grammar.js", "queries/highlights.scm"]:
            archive.extract(f"{EDITOR}/{name}", tmp, filter="data")
    grammar = tmp / EDITOR
    (grammar / "package.json").write_text('{"type":"commonjs"}')
    (grammar / "tree-sitter.json").write_text(json.dumps({
        "grammars": [{"name": "thermal", "scope": "source.thermal", "path": ".",
                      "file-types": ["th"], "highlights": "queries/highlights.scm"}],
        "metadata": {"version": "0.1.0"},
    }))
    # The CLI only emits classes for scopes defined by its theme. Keep every
    # capture, including Thermal's specialized keyword and declaration scopes.
    scopes = re.findall(r"@([\w.]+)", (grammar / "queries/highlights.scm").read_text())
    (grammar / "config.json").write_text(json.dumps({
        "parser-directories": [str(grammar.parent)], "theme": dict.fromkeys(scopes, 7),
    }))
    run("tree-sitter", "generate", "--abi", "14", cwd=grammar)
    return grammar


def highlight(path, source, grammar):
    lines = source.removesuffix("\n").split("\n")
    if not path.endswith(".th"):
        return [escape(line) for line in lines]
    output = run("tree-sitter", "highlight", "--html", "--css-classes", "--scope", "source.thermal",
                 "--config-path", "config.json", ROOT / path, cwd=grammar)
    rows = re.findall(r"<td class=line>(.*?)</td>", output, re.S)
    rows = [row.removesuffix("\n") for row in rows]
    # Never silently publish empty files, mangled Unicode or missing syntax.
    text = [unescape(re.sub(r"<[^>]+>", "", row)) for row in rows]
    if text != lines or (source.strip() and "<span " not in output):
        raise ValueError(f"Highlighting did not round-trip {path}")
    return rows


def listing(path, links, grammar):
    source = (ROOT / path).read_text(encoding="utf8")
    rows = highlight(path, source, grammar)

    def link(match):
        dest = posixpath.normpath(posixpath.join(posixpath.dirname(path), match[1]))
        if dest in links:
            return f'<a href="{links[dest]}">{match[0]}</a>'
        return match[0]

    html = []
    for number, row in enumerate(rows, 1):
        if row.startswith("<span class='keyword control import'>import</span>"):
            row = re.sub(r"&quot;(?:text:|asset:)?(\.\.?/[^&]+)&quot;", link, row)
        html.append(f'<span id="L{number}"><a class="number" href="#L{number}" '
                    f'aria-label="Line {number}">{number}</a>{row}</span>')
    return "".join(html)


def file_index(current, links):
    html = []
    for folder in ["src/", "migrations/", ""]:
        html.append(f'<b>{folder or "Project"}</b><ul>')
        for path, href in links.items():
            if not path.startswith(folder) or (not folder and "/" in path):
                continue
            name = escape(path.removeprefix(folder))
            item = f"<b>{name}</b>" if path == current else f'<a href="{href}">{name}</a>'
            html.append(f"<li><code>{item}</code></li>")
        html.append("</ul>")
    return "\n".join(html)


def build():
    # Only publish tracked application files, never the checkout or dist itself.
    paths = run("git", "ls-files", "-z", "--", "src/*.th", "src/*.txt",
                "migrations/*.sql", "migrations/meta/*.json", "thermal.json",
                "package.json", "README.md").rstrip("\0").split("\0")
    entry = json.loads((ROOT / "thermal.json").read_text())["entry"]
    if entry not in paths or any((ROOT / p).is_symlink() for p in paths):
        raise ValueError("Expected a tracked entry and regular source files")
    sha = run("git", "rev-parse", "HEAD").strip()
    repo = os.environ.get("GITHUB_REPOSITORY", "drew-harris/money-bot")
    page = Template((SITE / "index.html").read_text())
    pages = {path: "index.html" if path == entry else f"{path}.html" for path in paths}
    OUT.mkdir(parents=True, exist_ok=True)
    copyfile(SITE / "style.css", OUT / "style.css")
    with TemporaryDirectory() as tmp:
        grammar = parser(Path(tmp))
        for path, filename in pages.items():
            directory = posixpath.dirname(filename) or "."
            links = {p: quote(posixpath.relpath(f, directory)) for p, f in pages.items()}
            html = page.substitute(
                path=escape(path), repo=escape(repo), sha=sha, short=sha[:7],
                raw=quote(path), stylesheet=posixpath.relpath("style.css", directory),
                files=file_index(path, links), code=listing(path, links, grammar),
            )
            dest = OUT / filename
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_text(html, encoding="utf8")
    print(f"Built {len(paths)} files ({sum(p.endswith('.th') for p in paths)} Thermal) → dist/site")


if __name__ == "__main__":
    build()
