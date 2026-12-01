"""Shared fixtures."""

import pytest


@pytest.fixture(autouse=True)
def _config_folder_of_its_own(request, tmp_path):
    """Config files are written into Home Assistant's config folder: give
    every test with a Home Assistant an empty one."""
    if "hass" in request.fixturenames:
        request.getfixturevalue("hass").config.config_dir = str(tmp_path)
    yield
