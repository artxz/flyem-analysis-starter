"""Checks for a regular (non-editable) install, run from outside the checkout.

CI builds the wheel, installs it with only its core dependencies into a fresh
virtual environment, copies this file to a temporary folder and runs pytest
there. The file imports nothing from the repository. In a clone (editable
install) every test is skipped; `tests/test_package.py` covers that case.

Run by hand:

    pixi run -e dev python -m pip wheel . --no-deps --no-build-isolation -w dist
    python -m venv <venv> && <venv>/bin/pip install dist/*.whl pytest
    cp tests/installed/test_installed_copy.py <tmp> && cd <tmp> && <venv>/bin/pytest
"""

from __future__ import annotations

import importlib
import importlib.metadata
import os
import pkgutil
import subprocess
import sys
from pathlib import Path

import pytest

import flyem_analysis_starter as pkg
from flyem_analysis_starter import config

pytestmark = pytest.mark.skipif(
    config.PROJECT_ROOT is not None,
    reason="needs an installed copy, not a clone (see the module docstring)",
)

# Modules that import with the core dependencies alone (no extras).
CORE_MODULES = [
    "flyem_analysis_starter",
    "flyem_analysis_starter.config",
    "flyem_analysis_starter.neuprint_client",
    "flyem_analysis_starter.data",
    "flyem_analysis_starter.data.load",
    "flyem_analysis_starter.data.fetch",
    "flyem_analysis_starter.eyemap",
]


def test_imported_from_site_packages() -> None:
    """The package comes from the environment, not from a checkout on sys.path."""
    path = Path(pkg.__file__).resolve()
    assert "site-packages" in path.parts, path
    workspace = os.environ.get("GITHUB_WORKSPACE")
    if workspace:
        assert not path.is_relative_to(Path(workspace).resolve()), path


def test_version_comes_from_metadata() -> None:
    """`__version__` is the installed distribution's version."""
    assert pkg.__version__ == importlib.metadata.version("flyem-analysis-starter")
    assert pkg.__version__ != "0.0.0+unknown"


@pytest.mark.parametrize("name", CORE_MODULES)
def test_core_module_imports(name: str) -> None:
    """Each core module imports with only the core dependencies installed."""
    importlib.import_module(name)


def test_every_module_is_listed_or_needs_an_extra() -> None:
    """A new module either imports with core dependencies or fails on a missing extra."""
    for info in pkgutil.walk_packages(pkg.__path__, f"{pkg.__name__}."):
        if info.name in CORE_MODULES:
            continue
        try:
            importlib.import_module(info.name)
        except ModuleNotFoundError as err:
            # Allowed only for third-party packages, never for our own modules.
            assert err.name and not err.name.startswith(pkg.__name__), info.name


def test_folders_are_per_user() -> None:
    """Without a clone, data and cache go to the per-user platformdirs folders."""
    from platformdirs import user_cache_dir, user_data_dir

    name = "flyem-analysis-starter"
    assert config.DATA_DIR == Path(user_data_dir(name, appauthor=False)).resolve()
    assert config.CACHE_DIR == Path(user_cache_dir(name, appauthor=False)).resolve()


def test_package_data_is_installed() -> None:
    """The wheel ships the data manifest, eye maps and ROI assets."""
    for parts in [
        ("data_manifest.json",),
        ("eyemaps", "eyemap_mcns_f20240701", "right.xlsx"),
        ("rois", "roi_assets_manifest.json"),
        ("rois", "roi_meshes", "brain_shell.npz"),
    ]:
        assert config.params_path(*parts).is_file(), parts


def test_eyemap_reads_packaged_tables() -> None:
    """The eye-map helpers find their bundled tables."""
    from flyem_analysis_starter.eyemap import eyemap_dir

    assert (eyemap_dir() / "right.xlsx").is_file()


def test_missing_data_names_fetch_data(tmp_path: Path) -> None:
    """Loading before downloading points to fetch_data()."""
    from flyem_analysis_starter import data

    with pytest.raises(FileNotFoundError, match=r"fetch_data\(\)"):
        data.load_meta("malecns_v1.0", data_dir=tmp_path)


def test_dotenv_in_working_directory(tmp_path: Path) -> None:
    """An installed copy reads `.env` from the working directory."""
    (tmp_path / ".env").write_text(f"FLYEM_DATA_DIR={tmp_path / 'elsewhere'}\n")
    env = {k: v for k, v in os.environ.items() if not k.startswith("FLYEM_")}
    out = subprocess.run(
        [
            sys.executable,
            "-c",
            "from flyem_analysis_starter import config as c; print(c.DATA_DIR)",
        ],
        cwd=tmp_path,
        env=env,
        capture_output=True,
        text=True,
        check=True,
    ).stdout
    assert Path(out.strip()) == (tmp_path / "elsewhere").resolve()


def test_neuprint_needs_the_extra_or_a_token() -> None:
    """get_client() fails with a clear message: missing extra or missing token."""
    from flyem_analysis_starter.neuprint_client import (
        NeuprintConnectionError,
        get_client,
    )

    os.environ.pop("NEUPRINT_APPLICATION_CREDENTIALS", None)
    with pytest.raises((NeuprintConnectionError, ImportError)):
        get_client()
