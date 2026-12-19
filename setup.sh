#!/usr/bin/env bash
# setup.sh — one-shot bootstrap for the Ai-Hunting framework on Kali Linux (WSL2 or VPS).
#
# Idempotent: safe to re-run. Installs system deps, recon tooling, the opencode
# runtime, Node/Playwright + Python deps, creates the runtime log dirs, seeds a
# login.md from the template, then runs the preflight gate and the test suite.
#
# Usage:
#   chmod +x setup.sh && ./setup.sh
#
# Prereqs you provide yourself (secrets — never committed):
#   - A model API key, e.g.  export ANTHROPIC_API_KEY="sk-..."
#   - Credentials filled into ./login.md (owned email inbox for OTP/verification)
set -euo pipefail

say()  { printf '\n\033[1;36m==> %s\033[0m\n' "$*"; }
warn() { printf '\033[1;33m[warn] %s\033[0m\n' "$*"; }
ok()   { printf '\033[1;32m[ok] %s\033[0m\n' "$*"; }

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$ROOT"

# ---------------------------------------------------------------------------
# 1. System packages (apt — Kali/Debian)
# ---------------------------------------------------------------------------
if command -v apt >/dev/null 2>&1; then
  say "Installing system packages (sudo apt)"
  sudo apt update -y
  sudo apt install -y \
    python3 python3-pip python3-venv \
    nodejs npm \
    golang-go \
    chromium \
    git curl jq ffuf amass
  ok "system packages installed"
else
  warn "apt not found — install deps manually (python3, nodejs/npm, go, chromium, ffuf, amass)"
fi

# ---------------------------------------------------------------------------
# 2. ProjectDiscovery / recon tools via go install
# ---------------------------------------------------------------------------
if command -v go >/dev/null 2>&1; then
  say "Installing recon tools via go install"
  export PATH="$PATH:$(go env GOPATH)/bin"
  GO_TOOLS=(
    "github.com/projectdiscovery/subfinder/v2/cmd/subfinder@latest"
    "github.com/projectdiscovery/httpx/cmd/httpx@latest"
    "github.com/projectdiscovery/katana/cmd/katana@latest"
    "github.com/projectdiscovery/nuclei/v3/cmd/nuclei@latest"
    "github.com/lc/gau/v2/cmd/gau@latest"
    "github.com/tomnomnom/waybackurls@latest"
  )
  for t in "${GO_TOOLS[@]}"; do
    bin="$(basename "${t%@*}")"
    if command -v "$bin" >/dev/null 2>&1; then
      ok "$bin already present"
    else
      echo "  installing $bin ..."
      go install "$t" || warn "failed to install $bin (continue)"
    fi
  done
  GOBIN="$(go env GOPATH)/bin"
  if ! grep -qs "$GOBIN" "$HOME/.bashrc" 2>/dev/null; then
    echo "export PATH=\$PATH:$GOBIN" >> "$HOME/.bashrc"
    ok "added $GOBIN to ~/.bashrc PATH (open a new shell or 'source ~/.bashrc')"
  fi
else
  warn "go not found — skipping subfinder/httpx/katana/nuclei/gau/waybackurls"
fi

# ---------------------------------------------------------------------------
# 3. opencode CLI (the runtime that drives the framework)
# ---------------------------------------------------------------------------
if command -v opencode >/dev/null 2>&1; then
  ok "opencode already installed ($(opencode --version 2>/dev/null || echo present))"
else
  say "Installing opencode CLI"
  curl -fsSL https://opencode.ai/install | bash || warn "opencode install failed — see https://opencode.ai/docs"
fi

# ---------------------------------------------------------------------------
# 4. Node (Playwright evidence capture) + Python deps
# ---------------------------------------------------------------------------
if command -v npm >/dev/null 2>&1; then
  say "Installing Node deps + Playwright Chromium"
  npm install
  npx playwright install chromium || warn "playwright chromium install failed"
fi

say "Installing Python deps (pytest)"
pip3 install --user --quiet pytest || warn "pytest install failed"

# ---------------------------------------------------------------------------
# 5. Runtime directories required by the preflight gate
# ---------------------------------------------------------------------------
say "Creating runtime log directories"
mkdir -p logs/sessions logs/runs
ok "logs/sessions and logs/runs ready"

# ---------------------------------------------------------------------------
# 6. login.md (owned-account credentials for OTP/verification)
# ---------------------------------------------------------------------------
if [ -f login.md ]; then
  ok "login.md already present (left untouched)"
elif [ -f login.md.example ]; then
  cp login.md.example login.md
  warn "created login.md from template — EDIT IT and fill in your owned email password"
fi

# ---------------------------------------------------------------------------
# 7. Verify: preflight gate + test suite
# ---------------------------------------------------------------------------
say "Running preflight gate"
python3 scripts/runtime_preflight.py || { warn "preflight FAILED — fix the issues above before hunting"; exit 1; }

say "Running test suite"
python3 -m pytest -q || warn "some tests failed — review before hunting"

cat <<'DONE'

============================================================
 Ai-Hunting bootstrap complete.

 Next:
   1. export ANTHROPIC_API_KEY="sk-..."   (add to ~/.bashrc)
   2. edit ./login.md  — fill your owned email + password
   3. opencode         — then inside opencode run:  /hunt <authorized-target>

 Only hunt targets you are explicitly authorized to test.
============================================================
DONE
