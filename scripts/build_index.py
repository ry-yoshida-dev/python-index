"""Build a PEP 503 simple index of the wheels and sdists attached to the owner's GitHub Releases."""

from __future__ import annotations

import html
import json
import os
import re
import sys
import urllib.request
from dataclasses import dataclass
from pathlib import Path

API = "https://api.github.com"
DISTRIBUTION_SUFFIXES = (".whl", ".tar.gz")


@dataclass(frozen=True)
class Distribution:
    """A downloadable file of one project release."""

    project: str
    filename: str
    url: str
    sha256: str | None


def normalize(name: str) -> str:
    """Normalize a project name as PEP 503 requires."""
    return re.sub(r"[-_.]+", "-", name).lower()


def project_of(filename: str) -> str:
    """Read the project name from a wheel or sdist filename."""
    if filename.endswith(".whl"):
        return normalize(filename.split("-")[0])
    stem = filename.removesuffix(".tar.gz")
    return normalize(stem.rsplit("-", 1)[0])


def get_json(url: str, token: str | None) -> object:
    """Fetch one GitHub API page."""
    request = urllib.request.Request(url, headers={"Accept": "application/vnd.github+json"})
    if token:
        request.add_header("Authorization", f"Bearer {token}")
    with urllib.request.urlopen(request) as response:  # noqa: S310 - fixed https API host
        return json.load(response)


def get_all(url: str, token: str | None) -> list[dict[str, object]]:
    """Fetch every page of a GitHub API list."""
    items: list[dict[str, object]] = []
    page = 1
    while True:
        separator = "&" if "?" in url else "?"
        batch = get_json(f"{url}{separator}per_page=100&page={page}", token)
        assert isinstance(batch, list)
        items.extend(batch)
        if len(batch) < 100:
            return items
        page += 1


def collect(owner: str, token: str | None) -> list[Distribution]:
    """Collect the distributions attached to the releases of the owner's public repositories."""
    distributions: list[Distribution] = []
    for repository in get_all(f"{API}/users/{owner}/repos?type=owner", token):
        if repository.get("private") or repository.get("archived"):
            continue
        releases = get_all(f"{API}/repos/{owner}/{repository['name']}/releases", token)
        for release in releases:
            if release.get("draft"):
                continue
            assets = release.get("assets")
            assert isinstance(assets, list)
            for asset in assets:
                filename = str(asset["name"])
                if not filename.endswith(DISTRIBUTION_SUFFIXES):
                    continue
                digest = asset.get("digest")
                sha256 = str(digest).removeprefix("sha256:") if isinstance(digest, str) and digest.startswith("sha256:") else None
                distributions.append(Distribution(project_of(filename), filename, str(asset["browser_download_url"]), sha256))
    return distributions


def write_index(distributions: list[Distribution], output: Path) -> None:
    """Write the root page and one page per project."""
    projects: dict[str, list[Distribution]] = {}
    for distribution in distributions:
        projects.setdefault(distribution.project, []).append(distribution)
    simple = output / "simple"
    simple.mkdir(parents=True, exist_ok=True)
    root_links = "\n".join(f'<a href="{name}/">{name}</a><br>' for name in sorted(projects))
    (simple / "index.html").write_text(_page("Simple index", root_links))
    for name, files in projects.items():
        links = "\n".join(
            f'<a href="{html.escape(file.url)}{"#sha256=" + file.sha256 if file.sha256 else ""}">{html.escape(file.filename)}</a><br>'
            for file in sorted(files, key=lambda file: file.filename)
        )
        (simple / name).mkdir(exist_ok=True)
        (simple / name / "index.html").write_text(_page(f"Links for {name}", links))
    (output / "index.html").write_text(_page("ry-yoshida-dev Python index", '<a href="simple/">simple/</a>'))


def _page(title: str, body: str) -> str:
    return f'<!DOCTYPE html>\n<html>\n<head><meta name="pypi:repository-version" content="1.0"><title>{title}</title></head>\n<body>\n<h1>{title}</h1>\n{body}\n</body>\n</html>\n'


def main() -> None:
    """Build the index into the directory given as the only argument."""
    owner = os.environ.get("INDEX_OWNER", "ry-yoshida-dev")
    write_index(collect(owner, os.environ.get("GITHUB_TOKEN")), Path(sys.argv[1]))


if __name__ == "__main__":
    main()
