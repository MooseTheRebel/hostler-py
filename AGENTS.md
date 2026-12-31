# AGENTS.md

Guidance for AI coding agents working in this repository.

## What this is

hostler-py builds the `hostler` Python package from the Go library
`github.com/MooseTheRebel/hostler` with gopy. All behavior lives in the Go
library ([hostler]). This repository holds only the gopy build, the wheel
packaging, and the pytest suite.

## Layout

| Path | Responsibility |
|---|---|
| `go.mod`, `go.sum` | gopy and goimports as tool dependencies; hostler pinned to a `main` pseudo-version |
| `deps.go` | Blank import that keeps hostler in `go.mod` through `go mod tidy` |
| `setup.py`, `pyproject.toml`, `version.txt` | gopy + setuptools wheel |
| `tests/` | pytest suite run against the installed wheel |
| `.github/workflows/_build-and-test-wheels.yaml` | Wheel matrix build + pytest, shared by CI and publish |
| `.release-please-config.json`, `.release-please-manifest.json`, `CHANGELOG.md` | release-please; `version.txt` and `CHANGELOG.md` are bumped by its release PR |
| `scripts/test-lxd-in-vm.sh` | Builds the wheel and runs the LXD pytest suite inside a Multipass VM |
| `hostler/`, `build/`, `dist/`, `.venv/` | Generated; never edit, never commit |

## Commands

Go is pinned to Homebrew `go@1.26`; prefix Go commands with
`export PATH="$(brew --prefix go@1.26)/bin:$PATH"` (every `just` recipe does).

- `just build`: gopy build + wheel into `.venv`; `just validate` runs pytest against it.
- `just test-lxd`: LXD pytest suite inside a throwaway Multipass VM (~5–10 min).
- `just lint`: pre-commit (ruff, zizmor, codespell).

## Rules

- **No Python logic.** Fix behavior in [hostler] (golang), rebuild, and test here.
- **No mocks or fake CLIs.** Lifecycle tests use real backends and skip when
  absent, unless `HOSTLER_REQUIRE_BACKEND=lxd,multipass` makes skips fail.
- Python tooling uses `uv`, never poetry or bare `pip`.
- Little to no code comments; match the surrounding style.
- **Never hand-edit `version.txt`, `CHANGELOG.md` or the release-please
  manifest.** PR titles must be Conventional Commits; release-please owns versions.

## Gotchas

- **Only touch instances named `hostler-*`.** Dev machines have other VMs.
- **Python venv:** `just build` uses Homebrew `python@3.11` via
  `uv venv --python`, because uv-managed CPython is statically linked and
  gopy's `.so` segfaults on import. Inside Linux VMs, use the distro python3.
- **gopy package argument** is the import path `github.com/MooseTheRebel/hostler`,
  both in `just build` and in `setup.py`'s `CIBUILDWHEEL` branch.
- **gopy's build runs `go build -mod=mod`,** so gopy is a direct requirement in
  `go.mod`; the generated bindings import `gopyh`.
- **hostler comes from the public module,** not a sibling checkout. After a
  hostler change lands on `main`, run `go get github.com/MooseTheRebel/hostler@main`
  and `go mod tidy`. A temporary `replace => ../hostler` is fine locally but
  must never be committed: CI and the manylinux container have no `../hostler`.

[hostler]: https://github.com/MooseTheRebel/hostler
