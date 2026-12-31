# Development tasks for hostler-py.
# Install `just`: https://github.com/casey/just
#
# Run `just` (or `just --list`) to see all available recipes.

set shell := ["bash", "-euo", "pipefail", "-c"]

# gopy and goimports versions are pinned in go.mod (as Go 1.24+ tool
# dependencies); every consumer derives them from go.mod at recipe run-time.
#
# Go is pinned to the keg-only go@1.26 Homebrew formula, so every recipe that
# shells out to `go` must prepend its bin dir to PATH itself.

go_package := "github.com/MooseTheRebel/hostler"

# Show available recipes
default:
    @just --list

# Install all tooling needed for local development (macOS and Linux, via Homebrew)
setup:
    #!/usr/bin/env bash
    set -euo pipefail
    if ! command -v brew >/dev/null 2>&1; then
        echo "error: Homebrew is required. Install it from https://brew.sh, then re-run 'just setup'." >&2
        exit 1
    fi

    echo "==> Installing Go 1.26, Python 3.11, uv, pre-commit, just"
    brew install go@1.26 python@3.11 uv pre-commit just
    export PATH="$(brew --prefix go@1.26)/bin:$PATH"

    echo "==> Installing gopy and goimports"
    GOPY_VERSION="$(go list -m all | awk '$1 == "github.com/go-python/gopy" {print $2}')"
    go install "github.com/go-python/gopy@${GOPY_VERSION}"
    GOIMPORTS_VERSION="$(go list -m all | awk '$1 == "golang.org/x/tools" {print $2}')"
    go install "golang.org/x/tools/cmd/goimports@${GOIMPORTS_VERSION}"

    GOBIN="$(go env GOPATH)/bin"
    case ":$PATH:" in
        *":$GOBIN:"*) ;;
        *) echo "warning: $GOBIN is not on your PATH; add it to use gopy/goimports directly" >&2 ;;
    esac

    echo "Setup complete."

# Build the Python wheel (produces dist/hostler-*.whl) and install it into .venv
build:
    #!/usr/bin/env bash
    set -euo pipefail
    export PATH="$(brew --prefix go@1.26)/bin:$PATH"
    rm -rf .venv dist hostler build
    uv venv --python "$(brew --prefix python@3.11)/bin/python3.11"
    uv pip install pybindgen setuptools wheel "pytest>=8,<10"
    CGO_ENABLED=1 PATH="$PATH:$HOME/go/bin" gopy build -output=hostler -vm="$PWD/.venv/bin/python" {{ go_package }}
    .venv/bin/python setup.py bdist_wheel
    uv pip install dist/hostler-*.whl

# Run the pytest suite against the installed wheel
validate:
    cd tests && ../.venv/bin/python -m pytest -v --rootdir .. --import-mode=importlib -c ../pyproject.toml

# Run the LXD pytest suite inside a throwaway Multipass VM
test-lxd:
    scripts/test-lxd-in-vm.sh

# Run all linters via pre-commit
lint:
    pre-commit run --all-files

# Run what CI runs locally: lint, wheel build and validation
ci: lint build validate

# Remove build artifacts and the virtual environment
clean:
    rm -rf .venv dist build hostler hostler.egg-info __pycache__ tests/__pycache__ .pytest_cache
