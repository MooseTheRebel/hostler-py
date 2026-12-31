# hostler-py

Python bindings for [hostler](https://github.com/MooseTheRebel/hostler):
control LXD containers and Multipass VMs through one backend-neutral API. The
`hostler` Python package is generated from the Go library with
[gopy](https://github.com/go-python/gopy) and mirrors the Go API 1:1; see the
hostler README for backend behavior, naming rules, timeouts and environment
variables.

## Install

```sh
uv pip install hostler
```

Wheels are published for CPython 3.11–3.15 on macOS (x86_64, arm64) and Linux
(manylinux x86_64 and aarch64, musllinux aarch64). To build from source, see
[Development](#development).

## Usage

```python
import tempfile

import hostler
from hostler.go import Slice_string

kp = hostler.GenerateKeyPair(tempfile.mkdtemp(), "ed25519")
inst = hostler.Launch(
    hostler.LaunchOptions(
        Backend="multipass",
        CloudInit=hostler.CloudInitForUser("cloud-user", kp.PublicKey),
    )
)
try:
    inst.WaitForCloudInit(600)
    print(inst.Exec(Slice_string(["id", "-u"])).Stdout)
    print(inst.KnownHostsLine("ed25519"))
finally:
    inst.Delete()
```

Errors surface in Python as `RuntimeError`; every message starts with
`hostler: ` and names the backend and instance.

## Development

hostler-py builds against the public `github.com/MooseTheRebel/hostler`
module pinned in `go.mod`. To pick up new hostler commits:

```sh
go get github.com/MooseTheRebel/hostler@main && go mod tidy
```

To build against a local hostler checkout instead, add
`replace github.com/MooseTheRebel/hostler => ../hostler` to `go.mod` and
remove it before committing.

Requires [just](https://github.com/casey/just) and Homebrew; `just setup`
installs Go 1.26, Python 3.11, uv, pre-commit, gopy and goimports (versions
pinned in `go.mod`).

| Recipe | Purpose |
| --- | --- |
| `just build` | Build the wheel into `dist/` and install it into `.venv` |
| `just validate` | Run pytest against the installed wheel |
| `just test-lxd` | Run the LXD pytest suite in a throwaway Multipass VM |
| `just lint` | Run pre-commit (ruff, codespell, zizmor) |
| `just ci` | Lint, build and validate |

`HOSTLER_REQUIRE_BACKEND=lxd|multipass` (comma-separated) makes the lifecycle
tests fail instead of skip when that backend is unavailable.

## Releases

[release-please](https://github.com/googleapis/release-please) drives
releases from Conventional Commits on `main`. PR titles must follow
Conventional Commits (enforced by `lint-pr-title.yaml`); squash-merge so the
title becomes the commit message. Merging the release PR that release-please
opens bumps `version.txt`, updates `CHANGELOG.md`, tags `vX.Y.Z`, creates the
GitHub release, and runs `publish.yaml`, which builds and tests every wheel and
uploads them to PyPI through trusted publishing.

## License

MIT
