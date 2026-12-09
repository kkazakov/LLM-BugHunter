"""omp MCP wiring: `~/.omp/agent/mcp.json` must stay schema-valid.

omp's native user config is a plain `mcpServers` map with EXPLICIT transports:
`stdio` requires `command`, `http` requires `url`, and a server may never set
both. The writer has to produce that shape for both the stdio proxy and the
`--burp-url` Streamable HTTP endpoint, stay idempotent, and refuse to clobber a
malformed file.
"""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "setup_harness_mcp.py"


class OmpMcpWriterTests(unittest.TestCase):
    def _wire(self, tmp, *extra):
        home = Path(tmp)
        result = subprocess.run(
            [sys.executable, str(SCRIPT), "--omp", *extra],
            capture_output=True,
            text=True,
            env={**os.environ, "HOME": tmp, "USERPROFILE": tmp},
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        return json.loads((home / ".omp/agent/mcp.json").read_text(encoding="utf-8")), result

    def test_stdio_server_uses_explicit_stdio_transport(self):
        with tempfile.TemporaryDirectory() as tmp:
            cfg, _ = self._wire(tmp, "--command", "java", "--arg=-jar", "--arg=/tmp/mcp.jar")
            burp = cfg["mcpServers"]["burp"]
            self.assertEqual(burp["type"], "stdio")
            self.assertEqual(burp["command"], "java")
            self.assertEqual(burp["args"], ["-jar", "/tmp/mcp.jar"])
            self.assertNotIn("url", burp)

    def test_burp_url_uses_http_transport(self):
        with tempfile.TemporaryDirectory() as tmp:
            cfg, _ = self._wire(tmp, "--burp-url", "http://127.0.0.1:9876/mcp")
            burp = cfg["mcpServers"]["burp"]
            self.assertEqual(burp, {"type": "http", "url": "http://127.0.0.1:9876/mcp"})

    def test_hackerone_server_carries_env_and_stays_separate(self):
        with tempfile.TemporaryDirectory() as tmp:
            cfg, _ = self._wire(
                tmp, "--hackerone", "--burp-url", "http://127.0.0.1:9876/mcp"
            )
            self.assertEqual(sorted(cfg["mcpServers"]), ["burp", "hackerone"])
            self.assertEqual(cfg["mcpServers"]["hackerone"]["type"], "stdio")
            self.assertEqual(cfg["mcpServers"]["hackerone"]["command"], "python3")

    def test_existing_servers_are_preserved_and_rerun_is_idempotent(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / ".omp/agent/mcp.json"
            path.parent.mkdir(parents=True)
            path.write_text(
                json.dumps({"mcpServers": {"other": {"type": "stdio", "command": "keep-me"}}}),
                encoding="utf-8",
            )
            self._wire(tmp, "--command", "java")
            cfg, result = self._wire(tmp, "--command", "java")
            self.assertEqual(cfg["mcpServers"]["other"], {"type": "stdio", "command": "keep-me"})
            self.assertIn("already configured", result.stdout)

    def test_malformed_config_is_reported_and_left_intact(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / ".omp/agent/mcp.json"
            path.parent.mkdir(parents=True)
            path.write_text('{"mcpServers": []}', encoding="utf-8")
            result = subprocess.run(
                [sys.executable, str(SCRIPT), "--omp", "--command", "java"],
                capture_output=True,
                text=True,
                env={**os.environ, "HOME": tmp, "USERPROFILE": tmp},
            )
            self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
            self.assertIn("omp: cannot update", result.stdout)
            self.assertEqual(path.read_text(encoding="utf-8"), '{"mcpServers": []}')


if __name__ == "__main__":
    unittest.main()
