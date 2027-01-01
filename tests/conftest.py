"""Every test gets its own empty data folder, no keys and no network."""

import socket

import pytest

from marketintel import config
from marketintel.__main__ import main


@pytest.fixture(autouse=True)
def clean_settings(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "DATA", tmp_path)
    monkeypatch.setattr(config, "ALPHA_VANTAGE_API_KEY", "")
    monkeypatch.setattr(config, "GCP_PROJECT_ID", "")


@pytest.fixture(autouse=True)
def no_network(monkeypatch):
    connect = socket.socket.connect

    def only_this_computer(self, address):
        if self.family in (socket.AF_INET, socket.AF_INET6) and address[0] != "127.0.0.1":
            raise AssertionError(f"a test tried to reach {address[0]}")
        return connect(self, address)

    monkeypatch.setattr(socket.socket, "connect", only_this_computer)


@pytest.fixture(scope="session")
def sample_run(tmp_path_factory):
    """The data folder after one run on the sample, made once because it takes a few seconds."""
    folder = tmp_path_factory.mktemp("sample_run")
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(config, "DATA", folder)
        patch.setattr(config, "ALPHA_VANTAGE_API_KEY", "")
        assert main() == 0
    return folder
