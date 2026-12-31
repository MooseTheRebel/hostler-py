import re
import subprocess
from pathlib import Path

import hostler
import pytest
from hostler.go import Slice_string


def test_random_name():
    assert re.fullmatch(r"pytest-[a-z0-9]{4}", hostler.RandomName("pytest"))


def test_cloud_init_for_user():
    content = hostler.CloudInitForUser("cloud-user", "ssh-ed25519 AAAA test")
    assert content.startswith("#cloud-config\n")
    assert "name: cloud-user" in content


def test_generate_key_pair(tmp_path):
    kp = hostler.GenerateKeyPair(str(tmp_path), "rsa")
    assert kp.PublicKey.startswith("ssh-rsa ")
    assert Path(kp.PrivateKeyPath).exists()


def test_unknown_backend_raises():
    with pytest.raises(RuntimeError, match='unknown backend "podman"'):
        hostler.Launch(hostler.LaunchOptions(Backend="podman"))


@pytest.mark.parametrize("backend", ["multipass", "lxd"])
def test_lifecycle(backend, tmp_path, require_backend):
    require_backend(backend)
    kp = hostler.GenerateKeyPair(str(tmp_path), "ed25519")
    opts = hostler.LaunchOptions(
        Backend=backend,
        Name=hostler.RandomName("hostler"),
        CloudInit=hostler.CloudInitForUser("cloud-user", kp.PublicKey),
    )
    inst = hostler.Launch(opts)
    try:
        inst.WaitForCloudInit(600)
        res = inst.Exec(Slice_string(["id", "-u"]))
        assert res.Stdout == "0\n"
        known_hosts = tmp_path / "known_hosts"
        known_hosts.write_text(inst.KnownHostsLine("ed25519") + "\n")
        out = subprocess.run(
            [
                "ssh",
                "-o",
                "StrictHostKeyChecking=yes",
                "-o",
                f"UserKnownHostsFile={known_hosts}",
                "-o",
                "BatchMode=yes",
                "-i",
                kp.PrivateKeyPath,
                f"cloud-user@{inst.IPv4}",
                "echo ok",
            ],
            capture_output=True,
            text=True,
            check=True,
        )
        assert out.stdout == "ok\n"
    finally:
        inst.Delete()
        inst.Delete()
    with pytest.raises(RuntimeError, match="not found"):
        hostler.Get(backend, inst.Name)
