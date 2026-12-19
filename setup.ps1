# setup.ps1 - Windows-side bootstrap for Ai-Hunting on Kali Linux (WSL2).
#
# What it does (so you don't do it by hand):
#   1. Stops the PC from sleeping (long hunts/installs won't be interrupted).
#   2. Installs Kali on WSL2 if it isn't already there.
#   3. Prints the exact Kali commands to finish the install.
#
# Run in an ELEVATED PowerShell (Run as administrator):
#   powershell -ExecutionPolicy Bypass -File .\setup.ps1
#
#Requires -RunAsAdministrator
$ErrorActionPreference = 'Stop'
function Info($m) { Write-Host "==> $m" -ForegroundColor Cyan }
function Ok($m)   { Write-Host "[ok] $m"  -ForegroundColor Green }
function Warn($m) { Write-Host "[warn] $m" -ForegroundColor Yellow }

$Branch = 'claude/project-thread-hrw7kv'
$RepoUrl = 'https://github.com/tomyway/Ai-Hunting.git'

# ---------------------------------------------------------------------------
# 1. Keep the PC awake
# ---------------------------------------------------------------------------
Info 'Disabling sleep / hibernate (AC + DC)'
powercfg /change standby-timeout-ac 0
powercfg /change standby-timeout-dc 0
powercfg /change hibernate-timeout-ac 0
powercfg /change hibernate-timeout-dc 0
Ok 'PC will no longer sleep on its own (monitor timeout left unchanged)'

# ---------------------------------------------------------------------------
# 2. Ensure WSL + Kali
# ---------------------------------------------------------------------------
Info 'Checking installed WSL distributions'
$distros = ''
try { $distros = (wsl -l -q) -join "`n" } catch { Warn 'WSL not available yet' }

if ($distros -match 'kali-linux') {
    Ok 'kali-linux is already installed'
    $kaliReady = $true
}
else {
    Info 'Installing Kali on WSL2 (wsl --install -d kali-linux)'
    Warn 'If Windows asks for a reboot, reboot, then re-run this script.'
    Warn 'On first launch Kali will ask you to create a UNIX username + password.'
    wsl --install -d kali-linux
    $kaliReady = $false
}

# ---------------------------------------------------------------------------
# 3. Kali-side bootstrap
# ---------------------------------------------------------------------------
$kaliCmds = @"
cd ~
[ -d Ai-Hunting ] || git clone $RepoUrl
cd ~/Ai-Hunting
git fetch origin && git checkout $Branch && git pull --ff-only
chmod +x setup.sh && ./setup.sh
"@

if ($kaliReady) {
    Info 'Running the Kali-side bootstrap now (setup.sh)'
    Warn 'If apt/sudo asks for your Kali password, type it in this window.'
    wsl -d kali-linux -- bash -lic $kaliCmds
    Ok 'Kali-side bootstrap finished (check the output above for "preflight OK").'
}
else {
    Write-Host ''
    Warn 'Kali was just installed. Finish its first-run user setup, then run these inside Kali:'
    Write-Host '-----------------------------------------------------------------'
    Write-Host $kaliCmds
    Write-Host '-----------------------------------------------------------------'
}

Write-Host ''
Write-Host 'Still needed from you (secrets, not stored in the repo):' -ForegroundColor Magenta
Write-Host '  1. export ANTHROPIC_API_KEY="sk-..."   (inside Kali, add to ~/.bashrc)'
Write-Host '  2. edit ~/Ai-Hunting/login.md  -> fill your owned-email password'
Write-Host '  3. an authorized target, then inside opencode:  /hunt <target>'
