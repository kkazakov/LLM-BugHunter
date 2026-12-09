---
title: Multi-harness install
nav_order: 3
description: Run the LLM-BugHunter skills on OpenCode, Codex, Hermes Agent, Google AntiGravity, and omp — not just Claude Code.
---

# Multi-harness install

The 85 skills are plain **Agent Skills** (`SKILL.md` = `name` + `description` frontmatter + Markdown). That format is an open standard, so the *knowledge* runs on more than Claude Code. This page shows how to install it on **OpenCode**, **OpenAI Codex CLI**, **Hermes Agent**, **Google AntiGravity**, and **omp**.

Every skill's frontmatter is exactly `name` + `description` (no provenance keys, no trigger lists) and every `description` is ≤ 1024 chars — enforced by `scripts/lint_skills.py` and `tests/test_frontmatter_standard.py`. Provenance (`sources`, `report_count`, `curation`, `version`) and trigger keywords live in the Markdown body, so the same file loads unchanged on strict validators such as omp's `agent-plugins` provider.

> **What ports and what doesn't.** The **85 skills** (payloads, methodology, bypass tables, disclosed-report patterns) port to every harness below. The **`/hunt` slash commands, the plugin marketplace, and the `hunt-dispatch` subagent routing are Claude-Code-specific** and do **not** port — other harnesses get the knowledge, not the orchestration engine. **Burp MCP** ports to all of them (it's just an MCP server).

## Compatibility matrix (verified mid-2026)

| Harness | Reads `SKILL.md`? | Skill path it loads | MCP (Burp) | Slash commands |
|---|---|---|---|---|
| **Claude Code** (baseline) | ✅ native | `~/.claude/skills/` | ✅ | ✅ (`/hunt`, …) |
| **OpenCode** | ✅ native | reads `~/.claude/skills/` **and** `~/.agents/skills/` | ✅ `opencode.json` | ✅ own format |
| **Codex CLI** | ✅ native | `~/.agents/skills/` (does *not* read `~/.claude/`) | ✅ `~/.codex/config.toml` | ✅ own format |
| **Hermes Agent** | ✅ (agentskills.io) | `~/.hermes/skills/` | ✅ | ✅ own format |
| **Google AntiGravity** | ✅ native | `~/.gemini/config/skills/` | ✅ `~/.gemini/config/mcp_config.json` | ✅ own format |
| **omp** | ✅ native | `~/.omp/agent/skills/` (native, priority 100) **and** `~/.agents/skills/` (`agents` provider) | ✅ `~/.omp/agent/mcp.json` | ✅ own format (`~/.omp/agent/commands/*.md`) |

**Key:** `~/.agents/skills/` is the shared path read by **Codex + OpenCode + omp**. So copies cover everything: `~/.claude/skills/` (Claude) + `~/.agents/skills/` (Codex + OpenCode + omp), plus `~/.hermes/skills/` for Hermes, `~/.gemini/config/skills/` for Google AntiGravity, and `~/.omp/agent/skills/` for omp's native provider. Required frontmatter is identical across all harnesses (`name` lowercase-hyphen ≤64, `description` ≤1024) — our `scripts/lint_skills.py` enforces it, so **no per-skill conversion is needed**.

**omp specifics.** omp reads `~/.agents/skills/` through its `agents` provider, so `--agents` already makes the bundle load there with zero conversion. `--omp` additionally installs to `~/.omp/agent/skills/` (native provider, higher priority). If both directories hold identical copies, omp deduplicates them silently — installing both is safe.

## Install

One command installs the skills to every harness's path (copy install; existing skills are backed up outside the loading path):

```bash
# macOS / Linux
git clone https://github.com/kkazakov/LLM-BugHunter.git
cd LLM-BugHunter
bash scripts/install.sh --all          # Claude + ~/.agents/skills (Codex/OpenCode/omp) + ~/.hermes/skills + ~/.gemini/config/skills + ~/.omp/agent/skills
```

```powershell
# Windows (PowerShell)
git clone https://github.com/kkazakov/LLM-BugHunter.git
cd LLM-BugHunter
pwsh ./scripts/install.ps1 -All         # Claude + ~/.agents/skills (Codex/OpenCode/omp) + ~/.hermes/skills + ~/.gemini/config/skills + ~/.omp/agent/skills
```

Pick specific harnesses instead:

```bash
# macOS / Linux
bash scripts/install.sh                 # Claude Code only (default)
bash scripts/install.sh --agents        # + Codex & OpenCode & omp (~/.agents/skills)
bash scripts/install.sh --hermes        # + Hermes Agent (~/.hermes/skills)
bash scripts/install.sh --antigravity   # + Google AntiGravity (~/.gemini/config/skills)
bash scripts/install.sh --omp           # + omp native (~/.omp/agent/skills)
```

```powershell
# Windows (PowerShell)
pwsh ./scripts/install.ps1              # Claude Code only (default)
pwsh ./scripts/install.ps1 -Agents      # + Codex & OpenCode & omp (~/.agents/skills)
pwsh ./scripts/install.ps1 -Hermes      # + Hermes Agent (~/.hermes/skills)
pwsh ./scripts/install.ps1 -AntiGravity # + Google AntiGravity (~/.gemini/config/skills)
pwsh ./scripts/install.ps1 -Omp         # + omp native (~/.omp/agent/skills)
```

- **OpenCode** already reads `~/.claude/skills/`, so the plain installer (no flags) is enough for OpenCode — you don't need `--agents`/`-Agents` for it. That flag exists mainly for **Codex** (which reads only `~/.agents/skills/`).
  - *Caveat (verified):* OpenCode reads **both** `~/.claude/skills/` and `~/.agents/skills/`. If both are populated (e.g. you ran `--all`/`-All` for Codex too), OpenCode logs harmless `duplicate skill name` warnings and loads one copy — all 85 skills still work. Only populate `~/.agents/skills/` if you actually use Codex.
- **Codex and strict Agent Skills loaders** (verified by testing) hard-reject descriptions > 1024 chars, invalid YAML, and unknown frontmatter keys. Nothing has to be rewritten at install time any more: the source tree is already canonical, so every copy is byte-identical to `skills/`. `--normalize-frontmatter` (`-NormalizeFrontmatter`) is still accepted for backwards compatibility and is a **no-op**.
- **Uninstall** (`--uninstall` / `-Uninstall`) removes exactly what the installer placed, including `~/.omp/agent/skills/<skill>` when `--omp` was used, and leaves skills the bundle does not own untouched.

## Install as a plugin (Google AntiGravity)

The copy install above works on every harness. AntiGravity can also install the repo as a plugin (verified with `agy` 1.5.21): the skills and the HackerOne MCP arrive together, the MCP runs from the installed copy instead of your clone, and one command removes it all. Use one method or the other, so the skills are not installed twice.

```bash
agy plugin install /path/to/LLM-BugHunter
agy plugin list                                   # llm-bughunter, with the hackerone MCP server
agy plugin uninstall llm-bughunter
```

- **No AntiGravity manifest, on purpose.** `agy` converts the Claude Code plugin layout itself: the skills install as they are, and each slash command becomes a skill named `llm-bughunter-cmd-<command>` (written for Claude Code, so treat them as reference, not a tested port). A `.gemini-plugin/plugin.json` or a root `gemini-extension.json` switches that conversion off and the slash commands are dropped.
- **`mcp_config.json` at the repo root starts the HackerOne MCP** from the installed plugin. `${PLUGIN_ROOT}` is AntiGravity's variable for that directory; it does not expand `${CLAUDE_PLUGIN_ROOT}` there.
- **Logged-in tools:** the server inherits your shell environment, so export `HACKERONE_API_USERNAME` / `HACKERONE_API_TOKEN` before starting AntiGravity. Public tools need no key.

## Burp MCP on other harnesses

Your Burp MCP can be a stdio command or an HTTP endpoint. `--burp-mcp` (`-BurpMcp`, with a harness flag) wires it automatically by translating your **existing** Claude Code Burp definition (from `~/.claude.json`) — it backs up each config first. If you don't have a Claude-side definition (e.g. you installed PortSwigger's MCP Server BApp directly), pass its Streamable HTTP endpoint with `--burp-url http://127.0.0.1:9876/mcp` instead — OpenCode and Codex connect to it directly, no stdio proxy jar needed:

```bash
# macOS / Linux
bash scripts/install.sh --all --burp-mcp     # writes OpenCode, Codex, AntiGravity, and omp MCP config; prints Hermes guidance
```

```powershell
# Windows (PowerShell)
pwsh ./scripts/install.ps1 -All -BurpMcp      # writes OpenCode, Codex, AntiGravity, and omp MCP config; prints Hermes guidance
```

Or do it manually (replace the jar path / port with yours):

**OpenCode** — `~/.config/opencode/opencode.json`
```json
{
  "$schema": "https://opencode.ai/config.json",
  "mcp": {
    "servers": {
      "burp": {
        "type": "remote",
        "url": "http://127.0.0.1:9876/mcp",
        "oauth": false
      }
    }
  }
}
```
For a stdio proxy instead, use `"type": "local"` with `"command": ["java", "-jar", "~/.BurpSuite/mcp-proxy/mcp-proxy-all.jar", "--sse-url", "http://127.0.0.1:9876"]` inside the same `mcp.servers.burp` object. OpenCode V2 does **not** accept server names directly under `mcp`, and uses `disabled` rather than `enabled`. Check with `opencode mcp list`.

Upgrading from an older bundle? The installer removes any legacy `mcp.burp` / `mcp.hackerone` keys it finds while writing the V2 entry, so a stale duplicate is left behind no longer. Other `mcp` settings (such as `timeout`) are preserved.

**Codex** — `~/.codex/config.toml`
```toml
[mcp_servers.burp]
command = "java"
args = ["-jar", "~/.BurpSuite/mcp-proxy/mcp-proxy-all.jar", "--sse-url", "http://127.0.0.1:9876"]
```

**Google AntiGravity** — `~/.gemini/config/mcp_config.json`
```json
{
  "mcpServers": {
    "burp": {
      "command": "java",
      "args": ["-jar", "~/.BurpSuite/mcp-proxy/mcp-proxy-all.jar", "--sse-url", "http://127.0.0.1:9876"]
    }
  }
}
```

**omp** — `~/.omp/agent/mcp.json` (explicit transports; a server may not set both `command` and `url`)
```json
{
  "mcpServers": {
    "burp": {
      "type": "stdio",
      "command": "java",
      "args": ["-jar", "~/.BurpSuite/mcp-proxy/mcp-proxy-all.jar", "--sse-url", "http://127.0.0.1:9876"]
    }
  }
}
```
For the Streamable HTTP endpoint use `{"type": "http", "url": "http://127.0.0.1:9876/mcp"}` instead. Reload an open session with `/mcp reload`; `omp mcp list` shows where each server came from. A named profile reads `~/.omp/profiles/<name>/agent/mcp.json` instead of the default file.

**Hermes** — see the [Hermes MCP guide](https://hermes-agent.nousresearch.com/docs/guides/use-mcp-with-hermes); use the same `java -jar … --sse-url …` command.

## HackerOne MCP on other harnesses

The in-repo HackerOne MCP (`mcp/hackerone/server.py`, stdlib-only stdio) also translates 1:1. `--hackerone-mcp` wires it automatically (public tools need no key; set `HACKERONE_API_USERNAME` / `HACKERONE_API_TOKEN` before running to carry the logged-in tools into the config):

```bash
# macOS / Linux — wire both MCPs into every detected harness
bash scripts/install.sh --all --burp-mcp --hackerone-mcp
```

Or manually (replace `/path/to/LLM-BugHunter` with your clone):

**OpenCode** — `~/.config/opencode/opencode.json`
```json
{
  "$schema": "https://opencode.ai/config.json",
  "mcp": {
    "servers": {
      "hackerone": {
        "type": "local",
        "command": ["python3", "/path/to/LLM-BugHunter/mcp/hackerone/server.py"]
      }
    }
  }
}
```

**Codex** — `~/.codex/config.toml`
```toml
[mcp_servers.hackerone]
command = "python3"
args = ["/path/to/LLM-BugHunter/mcp/hackerone/server.py"]
```

**Google AntiGravity** — `~/.gemini/config/mcp_config.json`
```json
{
  "mcpServers": {
    "hackerone": {
      "command": "python3",
      "args": ["/path/to/LLM-BugHunter/mcp/hackerone/server.py"]
    }
  }
}
```

**omp** — `~/.omp/agent/mcp.json`
```json
{
  "mcpServers": {
    "hackerone": {
      "type": "stdio",
      "command": "python3",
      "args": ["/path/to/LLM-BugHunter/mcp/hackerone/server.py"]
    }
  }
}
```

**Hermes** — same stdio command under the `mcp_servers:` block; see the Hermes MCP guide. On Windows give the full path to `python.exe` (`python3` there is often the Store stub).

## Slash commands vs. portable equivalents

The 16 `commands/*.md` prompts stay **Claude-Code-only**: they are written against Claude Code conventions, and porting them per harness is out of scope. What ports everywhere is the deterministic Python layer — the `engine/*.py` modules and the `cbh` CLI (`pipx install llm-bughunter`, or `python3 scripts/cbh.py` from a clone). Everything else is plain English plus the skills themselves.

| Slash command | Portable equivalent |
|---|---|
| `/scope` | `cbh scope` / `engine/scope.py` |
| `/recon` | `cbh recon <target>` |
| `/surface` | `cbh surface <target>` |
| `/diff` | `cbh diff <target>` |
| `/triage` | `cbh triage <finding.md>` (the 7-Question Gate) |
| `/report` | `cbh report <finding.md>` |
| — | `cbh classify <url>` (no slash-command twin; maps a URL to `hunt-*` skills) |
| `/hunt`, `/chain`, `/autopilot`, `/validate`, `/remember`, `/pickup`, `/memory-gc`, `/intel`, `/token-scan`, `/web3-audit` | LLM-orchestrated: ask in plain English and the matching skills load (`hunt-dispatch` for the mode/set selection, `triage-validation` for `/validate`, …). No deterministic CLI twin. |

`engine/agent.py` (headless `claude -p` dispatch) is the one Claude-only engine module; every other `engine/*.py` module is harness-agnostic.

## Verify it loaded
- **OpenCode / Codex / Hermes / Google AntiGravity / omp:** open the tool and describe a task (e.g. *"test this endpoint for SSRF"*) — the matching `hunt-*` skill should auto-load by its description, same as in Claude Code.
- **Hermes:** `hermes skills` should list the bundle from `~/.hermes/skills/`.
- **omp:** `omp read skill://bb-methodology` resolves a single skill; `/mcp list` shows the wired MCP servers.

---

## Claude model runtime notes (Anthropic)

> **Heads-up — Anthropic runtime cyber safeguards.** Anthropic's models apply real-time safeguards that **block "vulnerability exploitation or offensive security tooling development" by default** — so even *authorized, in-scope* work can hit a refusal that isn't this bundle's doing. If you do authorized offensive security (pentest / bug bounty / red team), enroll in Anthropic's **free, application-based [Cyber Verification Program (CVP)](https://claude.com/form/cyber-use-case)** to get safeguards adjusted for legitimate dual-use work. (Mass data exfiltration and ransomware development stay prohibited and are *not* adjustable.) Details: [Anthropic — real-time cyber safeguards](https://support.claude.com/en/articles/14604842-real-time-cyber-safeguards-on-claude).

### Why your model switched mid-session

Separate from refusals, and easy to miss. On **Opus 5**, a narrow set of higher-risk cyber requests —
Anthropic names *exploit generation*, *binary-based vulnerability scanning* and *penetration testing* —
**fall back to Opus 4.8** rather than being refused. You get a notice and the response is labelled with
the model that answered, but in a long agentic run that is easy to scroll past, so it can look like
Opus 5 quietly got worse. See [why Claude switched models](https://support.claude.com/en/articles/16049681-why-claude-switched-models-in-your-conversation-with-opus-5).

What to do depends on what you are actually doing:

| Situation | What helps |
|---|---|
| **Auditing your own code** — reviewing a repo you own for defects | Say so. "Defensive review of my own repo", "check this against the OWASP Top 10", "secure refactor to remediate" describe the work accurately and read as remediation. This is not a workaround; the work genuinely is defensive. |
| **Authorized offensive work** — live engagement, PoC for a bounty submission | This is what the bundle is for, and the supported route is [CVP](https://claude.com/form/cyber-use-case). Do not reword an offensive engagement to look defensive to get past a classifier — enroll instead. |
| **You just want the switching off** | Settings → Capabilities disables automatic model switching. |

`/hunt` states the engagement frame (authorized, scope-bounded, remediable finding) on its first turn
for exactly this reason — engagement context belongs in the session explicitly, not implied.
