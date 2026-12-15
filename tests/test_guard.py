"""The repo guard: fails on secrets, real IDs, personal contact details, employer names
and filled company profiles. Fake values are assembled at runtime so this file stays clean."""

import hashlib
import subprocess
import sys
from pathlib import Path

from scripts.guard import scan

ROOT = Path(__file__).resolve().parent.parent


def write(root, rel, text):
    p = root / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text)
    return p


def kinds(findings):
    return {f.kind for f in findings}


def test_clean_tree_passes(tmp_path):
    write(tmp_path, "README.md", "Contact ana.diaz@newco.example about the demo.\n")
    write(tmp_path, "company/_template/profile.yaml", "company:\n  name: TODO\n")
    write(tmp_path, "company/demo/profile.yaml", "company:\n  name: Demo Co\n")
    assert scan(tmp_path) == []


def test_planted_aws_key_fails(tmp_path):
    fake = "AKIA" + "Z7Q2" * 4
    write(tmp_path, "config.py", f'KEY = "{fake}"\n')
    assert "secret" in kinds(scan(tmp_path))


def test_planted_generic_token_fails(tmp_path):
    fake = "xo" + "xb-" + "1234567890-abcdefghijkl"
    write(tmp_path, "notes.md", f"slack {fake}\n")
    assert "secret" in kinds(scan(tmp_path))


def test_planted_private_key_fails(tmp_path):
    header = "-----BEGIN " + "RSA PRIVATE KEY-----"
    write(tmp_path, "id.pem", header + "\nabc\n")
    assert "secret" in kinds(scan(tmp_path))


def test_planted_company_folder_fails(tmp_path):
    write(tmp_path, "company/acme/profile.yaml", "company:\n  name: Acme\n")
    findings = scan(tmp_path)
    assert "company-folder" in kinds(findings)
    assert any("acme" in f.path for f in findings)


def test_google_sheet_id_fails(tmp_path):
    url = "https://docs.google.com/spreadsheets/d/" + "1aB2cD3eF4gH5iJ6kL7mN8oP9qR0sT" + "/edit"
    write(tmp_path, "doc.md", url + "\n")
    assert "google-id" in kinds(scan(tmp_path))


def test_real_email_fails_but_example_domains_pass(tmp_path):
    write(tmp_path, "a.md", "ok: rep@demo.example, x@example.com\n")
    assert scan(tmp_path) == []
    write(tmp_path, "b.md", "someone" + "@" + "realcompany.io\n")
    assert "email" in kinds(scan(tmp_path))


def test_phone_number_fails(tmp_path):
    write(tmp_path, "c.md", "call " + "303" + "-555-" + "0142\n")
    assert "phone" in kinds(scan(tmp_path))


def test_hashed_employer_name_fails(tmp_path):
    blocked = {hashlib.sha256(b"globexcorp").hexdigest()}
    write(tmp_path, "d.md", "I built this at GlobexCorp.\n")
    assert "name" in kinds(scan(tmp_path, blocked_hashes=blocked))
    # two-word names are caught when written with a space too
    write(tmp_path, "d.md", "I built this at Globex Corp.\n")
    assert "name" in kinds(scan(tmp_path, blocked_hashes=blocked))


def test_ignores_venv_and_git(tmp_path):
    fake = "AKIA" + "Z7Q2" * 4
    write(tmp_path, ".venv/lib/x.py", fake)
    write(tmp_path, ".git/config", fake)
    assert scan(tmp_path) == []


def test_repo_itself_is_clean():
    findings = scan(ROOT)
    assert findings == [], "\n".join(str(f) for f in findings)


def test_cli_exit_code(tmp_path):
    write(tmp_path, "company/acme/profile.yaml", "x: 1\n")
    r = subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "guard.py"), str(tmp_path)],
        capture_output=True,
        text=True,
    )
    assert r.returncode == 1
    assert "company-folder" in r.stdout


def test_extra_file_in_demo_folder_fails(tmp_path):
    write(tmp_path, "company/demo/acme.yaml", "company:\n  name: Acme\n")
    assert "company-folder" in kinds(scan(tmp_path))


def test_profile_outside_company_folder_fails(tmp_path):
    write(tmp_path, "profiles/acme/profile.yaml", "company:\n  name: Acme\n")
    assert "company-folder" in kinds(scan(tmp_path))


def test_binary_outside_assets_fails_but_assets_pass(tmp_path):
    (tmp_path / "assets").mkdir()
    (tmp_path / "assets" / "header.png").write_bytes(b"\x89PNG\r\n\x1a\n\xff\xfe")
    assert scan(tmp_path) == []
    (tmp_path / "export.xlsx").write_bytes(b"PK\x03\x04\xff\xfe\x00")
    assert "unscanned" in kinds(scan(tmp_path))


def test_long_line_does_not_hang(tmp_path):
    import time

    write(tmp_path, "long.md", "a." * 200_000 + "\n")
    start = time.monotonic()
    scan(tmp_path)
    assert time.monotonic() - start < 5
