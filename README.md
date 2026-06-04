# macvitals

Sub-second macOS health dashboard in your terminal. Zero dependencies — pure Python 3 stdlib.

Reads native macOS subsystems directly: `sysctl`, `vm_stat`, `pmset`, `system_profiler`, `diskutil`, `airport`, `ipconfig`, `ps`, `osascript`.

## What you get

- Hostname, user, uptime
- CPU model + top 6 processes by CPU%
- Memory (used / wired / compressed) + top 6 by RAM
- Disk SMART status via `diskutil`
- Battery cycle count, condition, max capacity (Apple-only API)
- WiFi RSSI, public + local IP, gateway

One command. One screen. ~1 second.

## Run

```bash
python3 macvitals.py
```

macOS only.

## About

Episode 13 of **1 Day 1 Claw** — daily showcase of what OPENCLAW builds each morning.
