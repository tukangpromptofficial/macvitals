#!/usr/bin/env python3
"""
macvitals — one-shot macOS system health dashboard.
Pure stdlib. Reads native macOS subsystems via subprocess.
"""
import os
import re
import shutil
import socket
import subprocess
import sys
import time
from datetime import datetime, timedelta

C = {
    "reset": "\033[0m",
    "bold": "\033[1m",
    "dim": "\033[2m",
    "red": "\033[31m",
    "grn": "\033[32m",
    "ylw": "\033[33m",
    "blu": "\033[34m",
    "mag": "\033[35m",
    "cyn": "\033[36m",
    "wht": "\033[37m",
    "bgblu": "\033[44m",
}


def sh(cmd, timeout=5):
    try:
        out = subprocess.run(
            cmd, shell=True, capture_output=True, text=True, timeout=timeout
        )
        return out.stdout.strip()
    except Exception:
        return ""


def term_width():
    return shutil.get_terminal_size((80, 24)).columns


def hbar(pct, width=24, color="grn"):
    pct = max(0.0, min(100.0, pct))
    filled = int(round(pct / 100.0 * width))
    bar = "█" * filled + "░" * (width - filled)
    return f"{C[color]}{bar}{C['reset']} {pct:5.1f}%"


def color_for_pct(p, invert=False):
    if invert:
        p = 100 - p
    if p < 50:
        return "grn"
    if p < 80:
        return "ylw"
    return "red"


def box(title, lines, width=None):
    width = width or min(74, term_width() - 2)
    top = "╭─ " + title + " " + "─" * (width - len(title) - 4) + "╮"
    bot = "╰" + "─" * (width - 2) + "╯"
    out = [f"{C['cyn']}{top}{C['reset']}"]
    for ln in lines:
        plain = re.sub(r"\033\[[0-9;]*m", "", ln)
        pad = max(0, width - 4 - len(plain))
        out.append(f"{C['cyn']}│{C['reset']} {ln}{' ' * pad} {C['cyn']}│{C['reset']}")
    out.append(f"{C['cyn']}{bot}{C['reset']}")
    return "\n".join(out)


def banner():
    host = socket.gethostname()
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    user = os.environ.get("USER", "?")
    title = f"  MACVITALS  ──  {user}@{host}  ──  {now}  "
    pad = max(0, term_width() - len(title))
    return f"{C['bold']}{C['bgblu']}{C['wht']}{title}{' ' * pad}{C['reset']}"


def section_uptime():
    upt = sh("uptime")
    boot = sh("sysctl -n kern.boottime")
    m = re.search(r"sec = (\d+)", boot)
    since = ""
    if m:
        bt = datetime.fromtimestamp(int(m.group(1)))
        delta = datetime.now() - bt
        days = delta.days
        hours, rem = divmod(delta.seconds, 3600)
        mins = rem // 60
        since = f"{days}d {hours}h {mins}m  (booted {bt.strftime('%Y-%m-%d %H:%M')})"
    load = ""
    lm = re.search(r"load averages?:\s*([\d.]+)\s+([\d.]+)\s+([\d.]+)", upt)
    if lm:
        load = f"load 1m/5m/15m → {C['bold']}{lm.group(1)}{C['reset']}  {lm.group(2)}  {lm.group(3)}"
    return box("⏱  UPTIME", [f"up for {C['grn']}{since}{C['reset']}", load])


def section_cpu():
    model = sh("sysctl -n machdep.cpu.brand_string")
    cores = sh("sysctl -n hw.ncpu")
    perf = sh("sysctl -n hw.perflevel0.physicalcpu") or "?"
    eff = sh("sysctl -n hw.perflevel1.physicalcpu") or "?"
    top = sh("ps -Ao %cpu,comm -r | head -7 | tail -6")
    cpu_pct_raw = sh("ps -A -o %cpu | awk '{s+=$1} END {print s}'") or "0"
    try:
        cpu_pct = float(cpu_pct_raw) / int(cores)
    except Exception:
        cpu_pct = 0.0
    lines = [
        f"{C['bold']}{model}{C['reset']}",
        f"{cores} cores  ({perf}P + {eff}E)",
        f"usage  {hbar(cpu_pct, color=color_for_pct(cpu_pct))}",
        f"{C['dim']}top by cpu:{C['reset']}",
    ]
    for ln in top.splitlines():
        parts = ln.strip().split(None, 1)
        if len(parts) == 2:
            lines.append(f"  {C['ylw']}{parts[0]:>5}%{C['reset']}  {parts[1][:50]}")
    return box("⚙  CPU", lines)


def section_memory():
    total_b = int(sh("sysctl -n hw.memsize") or 0)
    vm = sh("vm_stat")
    page_size = 4096
    m = re.search(r"page size of (\d+)", vm)
    if m:
        page_size = int(m.group(1))
    stats = {}
    for k in ["free", "active", "inactive", "wired down", "compressed"]:
        mm = re.search(rf"Pages {k}:\s+(\d+)\.", vm)
        if mm:
            stats[k] = int(mm.group(1)) * page_size
    used = stats.get("active", 0) + stats.get("wired down", 0) + stats.get("compressed", 0)
    pct = (used / total_b * 100) if total_b else 0
    pressure = sh("memory_pressure 2>/dev/null | tail -2 | head -1") or ""
    pm = re.search(r"(\d+)%", pressure)
    pressure_pct = int(pm.group(1)) if pm else 0
    top = sh("ps -Ao rss,comm -m | head -7 | tail -6")
    lines = [
        f"total  {C['bold']}{total_b/1e9:.1f} GB{C['reset']}",
        f"used   {hbar(pct, color=color_for_pct(pct))}",
        f"free   {C['grn']}{stats.get('free',0)/1e9:5.2f} GB{C['reset']}    "
        f"wired  {C['mag']}{stats.get('wired down',0)/1e9:5.2f} GB{C['reset']}",
        f"compr  {C['cyn']}{stats.get('compressed',0)/1e9:5.2f} GB{C['reset']}    "
        f"pressure {C['ylw']}{pressure_pct}%{C['reset']} free",
        f"{C['dim']}top by ram:{C['reset']}",
    ]
    for ln in top.splitlines():
        parts = ln.strip().split(None, 1)
        if len(parts) == 2:
            try:
                mb = int(parts[0]) / 1024
                lines.append(f"  {C['mag']}{mb:6.0f} MB{C['reset']}  {parts[1][:48]}")
            except ValueError:
                pass
    return box("🧠 MEMORY", lines)


def section_disk():
    df = sh("df -h /")
    smart = sh("diskutil info disk0 | grep -E 'SMART|Solid State' | head -2")
    lines = []
    for ln in df.splitlines()[1:2]:
        parts = ln.split()
        if len(parts) >= 6:
            size, used, avail, pct = parts[1], parts[2], parts[3], parts[4]
            try:
                pn = float(pct.rstrip("%"))
            except ValueError:
                pn = 0
            lines.append(f"root   {hbar(pn, color=color_for_pct(pn))}")
            lines.append(
                f"size   {C['bold']}{size}{C['reset']}   "
                f"used {C['ylw']}{used}{C['reset']}   "
                f"free {C['grn']}{avail}{C['reset']}"
            )
    if smart:
        for ln in smart.splitlines():
            lines.append(f"{C['dim']}{ln.strip()}{C['reset']}")
    return box("💾 DISK", lines)


def section_battery():
    pm = sh("pmset -g batt")
    sp = sh("system_profiler SPPowerDataType")
    pct = ""
    state = ""
    pm_m = re.search(r"(\d+)%;\s*([^;]+);", pm)
    if pm_m:
        pct = pm_m.group(1)
        state = pm_m.group(2).strip()
    cycles = ""
    condition = ""
    maxcap = ""
    cm = re.search(r"Cycle Count:\s*(\d+)", sp)
    if cm:
        cycles = cm.group(1)
    cnm = re.search(r"Condition:\s*(.+)", sp)
    if cnm:
        condition = cnm.group(1).strip()
    mm = re.search(r"Maximum Capacity:\s*(\d+)%", sp)
    if mm:
        maxcap = mm.group(1)
    lines = []
    if pct:
        try:
            p = float(pct)
            lines.append(f"charge {hbar(p, color=color_for_pct(p, invert=True))}")
            lines.append(f"state  {C['cyn']}{state}{C['reset']}")
        except ValueError:
            pass
    if cycles:
        lines.append(f"cycles {C['bold']}{cycles}{C['reset']}   condition {C['grn']}{condition}{C['reset']}")
    if maxcap:
        lines.append(f"max capacity {C['mag']}{maxcap}%{C['reset']}")
    if not lines:
        lines = [f"{C['dim']}no battery (desktop?){C['reset']}"]
    return box("🔋 BATTERY", lines)


def section_network():
    ssid = sh(
        "/System/Library/PrivateFrameworks/Apple80211.framework/Versions/Current/Resources/airport -I 2>/dev/null | awk '/ SSID/ {print $2}'"
    )
    rssi = sh(
        "/System/Library/PrivateFrameworks/Apple80211.framework/Versions/Current/Resources/airport -I 2>/dev/null | awk '/agrCtlRSSI/ {print $2}'"
    )
    public_ip = sh("curl -s --max-time 2 https://api.ipify.org") or "?"
    local_ip = sh("ipconfig getifaddr en0") or "?"
    gateway = sh("route -n get default 2>/dev/null | awk '/gateway/ {print $2}'") or "?"
    lines = [
        f"wifi   {C['bold']}{ssid or '(not connected)'}{C['reset']}   "
        f"rssi {C['ylw']}{rssi or '?'} dBm{C['reset']}",
        f"local  {C['cyn']}{local_ip}{C['reset']}   gateway {C['mag']}{gateway}{C['reset']}",
        f"public {C['grn']}{public_ip}{C['reset']}",
    ]
    return box("📡 NETWORK", lines)


def section_processes():
    procs = sh("ps -A | wc -l").strip() or "?"
    threads = sh("ps -M | wc -l").strip() or "?"
    apps = sh(
        "osascript -e 'tell application \"System Events\" to count (every process whose visible is true)' 2>/dev/null"
    ).strip() or "?"
    lines = [
        f"total processes  {C['bold']}{procs}{C['reset']}",
        f"total threads    {C['bold']}{threads}{C['reset']}",
        f"visible apps     {C['bold']}{apps}{C['reset']}",
    ]
    return box("🧵 PROCESSES", lines)


def main():
    sys.stdout.write("\033[2J\033[H")
    print(banner())
    print()
    print(section_uptime())
    print(section_cpu())
    print(section_memory())
    print(section_disk())
    print(section_battery())
    print(section_network())
    print(section_processes())
    print()
    print(f"{C['dim']}macvitals · one-shot scan · {C['reset']}"
          f"{C['cyn']}OPENCLAW{C['reset']}")


if __name__ == "__main__":
    main()
