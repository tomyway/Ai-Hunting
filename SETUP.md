# SETUP — Running Ai-Hunting on Kali Linux (WSL2 or VPS)

`Ai-Hunting` is an autonomous bug-bounty framework that runs inside the
[**opencode**](https://opencode.ai) agent runtime. It needs a Kali-style
offensive toolchain (ffuf, httpx, katana, nuclei, subfinder, amass, gau,
waybackurls), Chrome for browser automation, Node/Playwright for evidence
capture, and Python for the learning engine. This guide gets it running.

> ⚠️ **Authorized use only.** Hunt only targets you are explicitly permitted to
> test (your own labs or bug-bounty programs that include the target in scope).
> The built-in scope lock is there to keep you inside that boundary — keep it on.

---

## Quick start (recommended: Kali on WSL2)

**Windows one-shot** — in an elevated PowerShell (Run as administrator), from the repo folder:

```powershell
powershell -ExecutionPolicy Bypass -File .\setup.ps1
```

`setup.ps1` stops the PC from sleeping, installs Kali on WSL2 if needed, then runs the
Kali-side `setup.sh` for you. (If Windows asks for a reboot during the Kali install,
reboot and re-run it.) To do the Windows part by hand instead:

```powershell
wsl --install -d kali-linux
```

```bash
# Inside Kali:
git clone https://github.com/tomyway/Ai-Hunting.git
cd Ai-Hunting
chmod +x setup.sh
./setup.sh                      # installs everything, runs preflight + tests
```

Then provide the three things the framework needs from you:

```bash
export ANTHROPIC_API_KEY="sk-..."          # add to ~/.bashrc to persist
nano login.md                              # fill your owned-email password
```

Launch:

```bash
opencode
# inside opencode:
/hunt <authorized-target>
```

---

## What `setup.sh` does

1. **System packages** (apt): python3/pip/venv, nodejs/npm, go, chromium, git,
   curl, jq, ffuf, amass.
2. **Recon tools** (go install): subfinder, httpx, katana, nuclei, gau,
   waybackurls → `~/go/bin` (added to PATH).
3. **opencode CLI** — the runtime that drives the framework.
4. **Node + Playwright** (`npm install`, `npx playwright install chromium`) for
   evidence capture.
5. **Python** `pytest` for the test suite / CI parity.
6. **Runtime dirs** `logs/sessions` and `logs/runs` (required by the preflight
   gate; not tracked in git).
7. **login.md** created from `login.md.example` if missing.
8. **Verify**: runs `scripts/runtime_preflight.py` (must print
   `preflight OK`) and the pytest suite (87 tests).

Re-running `setup.sh` is safe (idempotent).

---

## What you must provide (secrets — never committed)

| Item | Where | Why |
|------|-------|-----|
| Model API key | `export ANTHROPIC_API_KEY=...` (or opencode auth) | opencode needs a model to reason |
| Owned-email password | `login.md` | OTP / verification / reset-link reading during hunts |
| First target | `/hunt <target>` | must be authorized / in-scope |
| Burp Collaborator domain (optional) | session bootstrap | blind/OOB tests (SSRF/XXE/blind XSS) |

---

## Verifying it works

```bash
python3 scripts/runtime_preflight.py                 # → "preflight OK - workspace is ready"
python3 -m pytest -q                                 # → all tests pass
python3 scripts/skill_registry.py resolve \
    --scenario "login form sql injection" \
    --mode test --paths-only                         # → prints matching skill paths
```

---

## VPS instead of WSL

Same `setup.sh`, with two differences:
- **Chrome:** headless by default (`chromium --headless --no-sandbox`); use VNC if
  you want a headful browser for `chrome-devtools-mcp`.
- **VPN:** connect the program's VPN (e.g. OpenVPN) from inside the VPS before
  hunting, so traffic egresses from the VPS.

A VPS is better for long / always-on hunts (no need to keep your PC awake) and
for a clean, separated egress IP.

---

## Commands

| Command | Purpose |
|---------|---------|
| `/hunt <target>` | full autonomous hunt |
| `/understand <target>` | map the app (auth, roles, flows) |
| `/scan <target>` | scoped recon/triage |
| `/recon <target>` / `/dorking <target>` | collection only |
| `/mindmap <target>` | consolidate target intelligence |
| `/report` | formal report from validated findings (gated) |
| `/update` | fetch → process → index writeups → relearn |
