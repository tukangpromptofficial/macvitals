🎬 SCRIPT — Episode 13: 1 Day 1 Claw — MacVitals

🪝 HOOK (3-5 detik):
"Tools lain bisa scan komputer lo? Cuma bisa ngomongin doang. OPENCLAW jalanin, baca battery cycles, SMART status, top processes, RSSI WiFi — full macOS health report dalam 1 detik."

🎥 DEMO FLOW (15-30 detik):
1. Terminal — "python3 macvitals.py, satu command doang"
2. Banner muncul — hostname, user, timestamp
3. Uptime — "15 hari, 12 jam, gak pernah restart"
4. CPU section — "Apple M4, 4P + 6E core, top 6 process by CPU, real-time"
5. Memory — "Used 46%, wired, compressed, top 6 by RAM"
6. Disk — "SMART status: Verified — itu cuma bisa lo dapet dari diskutil, gak ada di web"
7. Battery — "Cycle count, condition, max capacity — Apple-only API"
8. Network — "RSSI WiFi pake airport, public + local IP, gateway"
9. "Tools lain kasih lo template Python. OPENCLAW jalanin di Mac lo, baca data real."

🏁 CLOSING (3-5 detik):
"Episode 13 ✅. 15 project, semua di-build OPENCLAW tiap pagi. Besok? OPENCLAW bikin tools baru lagi. Stay tuned."

📝 NOTES:
- Tech: Python 3 stdlib only (zero deps)
- Data sources: sysctl, vm_stat, pmset, system_profiler, diskutil, airport, ipconfig, ps, osascript
- Single command: `python3 macvitals.py`
- One-shot scan, ~1 detik runtime
- Output: ANSI-colored boxed dashboard di terminal
- macOS-only (pake Apple private framework airport + macOS-specific sysctl keys)
