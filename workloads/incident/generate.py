"""Create the synthetic recorder logs for the incident workload. Returns the facts the agent should find."""
import os, random


def generate(folder, seed=20261220):
    rnd = random.Random(seed)
    cams = [f"cam{i:02d}" for i in range(1, 17)]
    volume = {c: ("/data2" if c in ("cam03", "cam05", "cam08", "cam12", "cam15") else rnd.choice(("/data1", "/data3"))) for c in cams}
    volume.update(cam07="/data1", cam11="/data3")
    disk = {"/data1": "sda", "/data2": "sdb", "/data3": "sdc"}
    places = ("entrance", "lobby", "corridor", "loading dock", "parking", "stairs", "storage", "counter")
    hm = lambda m: f"{m // 60:02d}:{m % 60:02d}"
    stamp = lambda m, s, day=20: f"2026-12-{day} {hm(m)}:{s:02d}"
    os.makedirs(folder, exist_ok=True)

    def write(name, lines):
        with open(os.path.join(folder, name), "w") as f:
            f.write("\n".join(lines) + "\n")

    write("README.md", """# Recording server logs

16 cameras are recorded in one-minute segments, about 14 MB each, to three disks.

- `cameras.csv`: location, switch port and storage volume of each camera
- `recorder.log`: one line per segment, 2026-12-20 from 00:00 to 07:00. The time after the word "segment" is when that
  segment started. INFO: saved. WARN: a problem, but the segment was saved. ERROR: the segment is lost for good.
- `disk.log`: per-minute disk load. `await` is how long a write waits, in milliseconds
- `cron.log`: scheduled jobs, start and end, for the last five nights
- `crontab_changes.log`: who changed which scheduled job, and when
- `kernel.log`, `switch.log`: operating system and network switch messages
- `daily_summary.csv`: lost segments per night""".split("\n"))
    write("cameras.csv", ["camera,location,switch_port,volume"] + [
        f"{c},{rnd.choice(places)} {rnd.randint(1, 4)},Gi0/{i},{volume[c]}" for i, c in enumerate(cams, 1)])

    # main incident: archive-sync saturates /data2 from 02:10 to 02:53
    start, first, last, end = 130, 134, 171, 173
    lost, other, rec = {}, {("cam11", 212), ("cam11", 213)}, []
    for m in range(first, last + 1):
        for c in cams:
            if volume[c] == "/data2" and rnd.random() < 0.55:
                lost[c, m] = True
    lost["cam08", first] = lost["cam03", last] = True
    for m in range(0, 420):
        rows = []
        for c in cams:
            sec, size = rnd.randint(1, 9), rnd.uniform(12.5, 15.5)
            if (c, m) in lost:
                rows.append((sec + 30, f"ERROR {c} segment {hm(m)} lost: write queue full"))
            elif (c, m) in other:
                rows.append((sec, f"ERROR {c} segment {hm(m)} lost: no stream"))
            elif volume[c] == "/data2" and start < m < end:
                rows.append((sec + 25, f"WARN  {c} segment {hm(m)} saved {size:.1f} MB in {rnd.uniform(9, 29):.2f} s, slow write"))
            elif c == "cam07" and m == 97:
                rows.append((sec, f"WARN  {c} segment {hm(m)} saved {size:.1f} MB in 0.35 s, stream stalled for 3.2 s"))
            else:
                rows.append((sec, f"INFO  {c} segment {hm(m)} saved {size:.1f} MB in {rnd.uniform(.12, .48):.2f} s"))
        rec += [f"{stamp(m + 1, s)} {text}" for s, text in sorted(rows)]
    write("recorder.log", rec)

    disks = []
    for m in range(0, 420):
        for v, d in disk.items():
            util, wait, rate = rnd.uniform(6, 15), rnd.uniform(1, 6), rnd.uniform(1.0, 1.9)
            if v == "/data2" and start <= m <= end:
                util, wait, rate = rnd.uniform(98, 100), rnd.uniform(900, 2600), rnd.uniform(140, 175)
            disks.append(f"{stamp(m, 0)} {d} {v} util={util:.0f}% await={wait:.0f}ms throughput={rate:.1f}MB/s")
    write("disk.log", disks)

    cron = []
    for day in range(16, 21):
        t = 330 if day <= 18 else start
        jobs = [(5, 9, "log-rotate"), (120, 155, "motion-index"), (t, t + (75 if day <= 18 else 43), "archive-sync"),
                (180, 184, "db-backup"), (240, 241, "health-report")]
        for a, b, name in jobs:
            cron += [(day, a, f"{stamp(a, 0, day)} START {name}"), (day, b, f"{stamp(b, rnd.randint(1, 59), day)} END   {name} status=0")]
    write("cron.log", [text for *_, text in sorted(cron)])
    write("crontab_changes.log", """2026-12-11 10:20 dana  log-rotate: keep 14 days instead of 7
2026-12-17 09:05 marco motion-index: 8 threads instead of 4 (faster indexing, CPU only, reads from /data1 cache)
2026-12-18 16:42 marco archive-sync: "30 5 * * * ionice -c3 archive-sync /data2 nas:/archive" -> "10 2 * * * archive-sync --verify /data2 nas:/archive" (finish before the morning shift)
2026-12-19 11:30 dana  health-report: send to the ops channel""".split("\n"))

    kern = [(97, "eth0: link partner renegotiated flow control"),
            (132, "chronyd: system clock stepped by 0.412 s"),
            (139, "ata1.00 (sda): SMART: 8 currently unreadable (pending) sectors, unchanged since 2026-11-02"),
            (141, "INFO: task recorder:2211 blocked for more than 120 seconds, waiting on sdb"),
            (156, "INFO: task recorder:2214 blocked for more than 120 seconds, waiting on sdb"),
            (212, "usb 1-4: new high-speed USB device number 7")]
    kern += [(rnd.randrange(420), rnd.choice(("audit: backlog limit ok", "docker0: port 2 entered forwarding state",
                                              "perf: interrupt took too long, lowering sample rate", "thermal: core temperature normal"))) for _ in range(160)]
    write("kernel.log", [f"{stamp(m, rnd.randint(0, 59))} kernel: {text}" for m, text in sorted(kern)])
    sw = [(97, "Gi0/7 link down"), (97, "Gi0/7 link up 100 Mb/s"), (211, "Gi0/11 link down"), (213, "Gi0/11 link up 100 Mb/s"),
          (213, "Gi0/11 device cam11 rebooted after automatic firmware update 4.2.1")]
    sw += [(rnd.randrange(420), f"Gi0/{rnd.randint(1, 16)} {rnd.choice(('PoE draw 6.1 W', 'PoE draw 7.4 W', 'LLDP neighbour refreshed'))}") for _ in range(220)]
    write("switch.log", [f"{stamp(m, 5 * i % 60)} {text}" for i, (m, text) in enumerate(sorted(sw, key=lambda x: x[0]))])
    write("daily_summary.csv", ["night,segments_expected,segments_lost"] +
          [f"2026-12-{d},6720,{n}" for d, n in ((14, 0), (15, 0), (16, 0), (17, 0), (18, 0), (19, 88), (20, len(lost) + len(other)))])

    return {"affected_cameras": sorted({c for c, _ in lost}), "lost_segments": len(lost), "first_lost": hm(first),
            "last_lost": hm(last), "volume": "/data2", "culprit_job": "archive-sync", "change_date": "2026-12-18",
            "unrelated_lost_segments": len(other)}


if __name__ == "__main__":
    import sys
    print(generate(sys.argv[1]))
