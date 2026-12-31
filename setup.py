import json
import os
import subprocess
import sys
from pathlib import Path

import setuptools
from setuptools import Extension
from setuptools.command.build_ext import build_ext

PACKAGE_PATH = "hostler"
PACKAGE_NAME = "hostler"
GO_PACKAGE = "github.com/MooseTheRebel/hostler"

this_directory = Path(__file__).parent
readme = this_directory / "README.md"
long_description = readme.read_text() if readme.exists() else ""
version = (this_directory / "version.txt").read_text(encoding="utf-8").strip()

common_kwargs = {
    "name": PACKAGE_NAME,
    "version": version,
    "author": "MooseTheRebel",
    "author_email": "MooseTheRebel@users.noreply.github.com",
    "description": "Python bindings for hostler: control LXD containers and Multipass VMs.",
    "long_description": long_description,
    "long_description_content_type": "text/markdown",
    "url": "https://github.com/MooseTheRebel/hostler-py",
    "license": "MIT",
    "classifiers": [
        "Programming Language :: Python :: 3",
        "Operating System :: OS Independent",
    ],
    "include_package_data": True,
}

if os.getenv("CIBUILDWHEEL") == "1":
    if sys.platform == "darwin":
        PYTHON_BINARY = os.getenv("PYTHON_BINARY_PATH", sys.executable)
        if PYTHON_BINARY == sys.executable:
            subprocess.run(
                [sys.executable, "-m", "pip", "install", "pybindgen"], check=False
            )
    else:
        PYTHON_BINARY = sys.executable
        subprocess.run(
            [sys.executable, "-m", "pip", "install", "pybindgen"], check=False
        )

    def _generate_path_with_gopath() -> str:
        go_path = (
            subprocess.check_output(["go", "env", "GOPATH"]).decode("utf-8").strip()
        )
        return f"{os.getenv('PATH')}:{go_path}/bin"

    class CustomBuildExt(build_ext):
        def build_extension(self, ext: Extension):
            bin_path = _generate_path_with_gopath()
            go_env = json.loads(
                subprocess.check_output(["go", "env", "-json"]).decode("utf-8").strip()
            )

            destination = (
                os.path.dirname(os.path.abspath(self.get_ext_fullpath(ext.name)))
                + f"/{PACKAGE_NAME}"
            )

            subprocess.check_call(
                [
                    "gopy",
                    "build",
                    "-no-make",
                    "-dynamic-link=True",
                    "-output",
                    destination,
                    "-vm",
                    PYTHON_BINARY,
                    *ext.sources,
                ],
                env={"PATH": bin_path, **go_env, "CGO_LDFLAGS_ALLOW": ".*"},
            )

            with open(f"{destination}/__init__.py", "w") as f:
                f.write(f"from .{PACKAGE_PATH} import *")

    setuptools.setup(
        **common_kwargs,
        cmdclass={"build_ext": CustomBuildExt},
        ext_modules=[Extension(PACKAGE_NAME, [GO_PACKAGE])],
    )
else:
    package_dir = this_directory / PACKAGE_NAME
    if not package_dir.is_dir():
        sys.exit(
            f"error: {package_dir} not found; run `gopy build` first (use `just build`)"
        )
    (package_dir / "__init__.py").write_text(f"from .{PACKAGE_PATH} import *\n")

    setuptools.setup(
        **common_kwargs,
        packages=setuptools.find_packages(include=[PACKAGE_NAME]),
        py_modules=[f"{PACKAGE_NAME}.{PACKAGE_PATH}"],
        package_data={PACKAGE_NAME: ["*.so"]},
    )
