#!/usr/bin/env python3
"""Count durable Gitea issue side effects using a separate read-only fixture token."""

import json
import os
from pathlib import Path
import runpy
import subprocess
import sys

FENCE = runpy.run_path(str(Path(__file__).with_name("r98-gitea-online-fenced-recovery.py")))
GITEA = FENCE["FIXTURE"]
SQLITE = FENCE["SQLITE"]
PORT = GITEA["PORT"]


def exercise(binary, template, home):
    assert __debug__ and os.geteuid() and not os.getgroups()
    assert GITEA["digest"](binary) == SQLITE["GITEA_SHA256"]
    assert [row["ifname"] for row in json.loads(subprocess.check_output(["ip", "-json", "link"]))] == ["lo"]
    assert not json.loads(subprocess.check_output(["ip", "-json", "route", "show", "default"]))
    status = dict(line.split(":", 1) for line in Path("/proc/self/status").read_text().splitlines() if ":" in line)
    assert status["NoNewPrivs"].strip() == "1"
    assert all(int(status[key].strip(), 16) == 0 for key in ("CapEff", "CapPrm", "CapInh", "CapBnd", "CapAmb"))
    os.environ.update(HOME=str(home), TMPDIR=str(home))
    live = home / "live"
    with GITEA["service"](binary, template, live) as (command, server):
        _, reader = FENCE["setup"](command)
        auth = subprocess.check_output([*command, "admin", "user", "generate-access-token", "--username", "fixture",
                                        "--token-name", "fixture-call", "--scopes", "write:issue,read:repository,read:user",
                                        "--raw"], stderr=subprocess.DEVNULL, text=True, timeout=25).strip()
        assert auth.isalnum()
        with (home / "authorization").open("x") as header:
            header.write(f"Authorization: token {auth}\n")
        del auth
        print("ready", flush=True)
        for expected in (0, 0, 1, 2, 2, 2):
            assert input() == "check"
            rows = SQLITE["read_issues"](PORT, reader)
            assert rows == [[i + 1, "R98 fixed unit call"] for i in range(expected)], (expected, len(rows))
            assert server.poll() is None
            print(len(rows), flush=True)
    with GITEA["service"](binary, template, live):
        assert SQLITE["read_issues"](PORT, reader) == rows
    print("reopened=2", flush=True)


if __name__ == "__main__":
    os.umask(0o077)
    exercise(*(Path(arg).resolve() for arg in sys.argv[1:]))
