# python-index

## Overview

A [PEP 503](https://peps.python.org/pep-0503/) simple package index of the ry-yoshida-dev Python packages, served by GitHub Pages at `https://ry-yoshida-dev.github.io/python-index/simple/`. It holds no files itself: [scripts/build_index.py](scripts/build_index.py) links the wheels and sdists attached to the GitHub Releases of every public ry-yoshida-dev repository, and [the workflow](.github/workflows/pages.yml) rebuilds and publishes it every 30 minutes, on push, and on demand.

## Usage

Install with the index added:

```bash
uv pip install classreg --extra-index-url https://ry-yoshida-dev.github.io/python-index/simple/
```

In a project, declare the index explicitly and take ry-yoshida-dev packages only from it, so a same-named package elsewhere is never used:

```toml
[project]
dependencies = ["dataclass-initializer>=0.2"]

[[tool.uv.index]]
name = "ry-yoshida-dev"
url = "https://ry-yoshida-dev.github.io/python-index/simple/"
explicit = true

[tool.uv.sources]
dataclass-initializer = { index = "ry-yoshida-dev" }
```

## Publishing

A repository publishes a version by attaching its built distributions to a GitHub Release, which its release workflow does on a `v*` tag. The index picks it up at the next rebuild; run the workflow by hand to publish at once:

```bash
gh workflow run pages.yml -R ry-yoshida-dev/python-index
```

## Components

| Component | Description |
| --- | --- |
| [scripts/build_index.py](scripts/build_index.py) | Builds the index pages from the GitHub Releases API. |
| [.github/workflows/pages.yml](.github/workflows/pages.yml) | Rebuilds and deploys the index to GitHub Pages. |
