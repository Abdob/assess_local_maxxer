# incident: passed

## Task

Some camera footage is missing for the night of 2026-12-20. The folder holds the logs of the recording server;
README.md explains each file.

Investigate and find the main incident: which cameras lost segments because of it, when, and what caused it. Be
careful: several other things happened that night, and not all of them matter. Losses with a different cause must be
counted separately.

Write your findings to `report.json` with exactly these keys:

- `affected_cameras`: sorted list of the cameras that lost segments in the main incident
- `lost_segments`: number of segments lost in the main incident
- `first_lost` and `last_lost`: start time "HH:MM" of the first and last segment lost in the main incident
- `volume`: the storage volume involved
- `culprit_job`: name of the scheduled job that caused it
- `change_date`: date "YYYY-MM-DD" of the configuration change that introduced the problem
- `unrelated_lost_segments`: number of segments lost that night for a different reason
- `recommendation`: one sentence on how to fix it

Check your numbers against the logs before you finish, then summarise the incident in a few sentences.


## Qwen4

I'll start by exploring the folder.

**run_command**

````
{"command":"ls -la; echo ---; cat README.md"}
````

**Tool result**

````
total 604
drwx------ 2 1000 1000   4096 Dec 29 10:52 .
drwxr-xr-x 1    0    0   4096 Dec 29 10:52 ..
-rw-rw-r-- 1 1000 1000    759 Dec 29 10:52 README.md
-rw-rw-r-- 1 1000 1000    534 Dec 29 10:52 cameras.csv
-rw-rw-r-- 1 1000 1000   2135 Dec 29 10:52 cron.log
-rw-rw-r-- 1 1000 1000    422 Dec 29 10:52 crontab_changes.log
-rw-rw-r-- 1 1000 1000    167 Dec 29 10:52 daily_summary.csv
-rw-rw-r-- 1 1000 1000  86673 Dec 29 10:52 disk.log
-rw-rw-r-- 1 1000 1000  11087 Dec 29 10:52 kernel.log
-rw-rw-r-- 1 1000 1000 471626 Dec 29 10:52 recorder.log
-rw-rw-r-- 1 1000 1000  10024 Dec 29 10:52 switch.log
---
# Recording server logs

16 cameras are recorded in one-minute segments, about 14 MB each, to three disks.

- `cameras.csv`: location, switch port and storage volume of each camera
- `recorder.log`: one line per segment, 2026-12-20 from 00:00 to 07:00. The time after the word "segment" is when that
  segment started. INFO: saved. WARN: a problem, but the segment was saved. ERROR: the segment is lost for good.
- `disk.log`: per-minute disk load. `await` is how long a write waits, in milliseconds
- `cron.log`: scheduled jobs, start and end, for the last five nights
- `crontab_changes.log`: who changed which scheduled job, and when
- `kernel.log`, `switch.log`: operating system and network switch messages
- `daily_summary.csv`: lost segments per night

[exit code 0]
````

## Qwen4



**run_command**

````
{"command":"cat cameras.csv; echo ---; cat daily_summary.csv; echo ---; cat crontab_changes.log; echo ---; cat cron.log"}
````

**Tool result**

````
camera,location,switch_port,volume
cam01,loading dock 2,Gi0/1,/data1
cam02,counter 3,Gi0/2,/data1
cam03,loading dock 2,Gi0/3,/data2
cam04,counter 1,Gi0/4,/data3
cam05,loading dock 1,Gi0/5,/data2
cam06,loading dock 2,Gi0/6,/data3
cam07,corridor 1,Gi0/7,/data1
cam08,entrance 3,Gi0/8,/data2
cam09,counter 1,Gi0/9,/data1
cam10,loading dock 1,Gi0/10,/data3
cam11,corridor 3,Gi0/11,/data3
cam12,entrance 3,Gi0/12,/data2
cam13,parking 2,Gi0/13,/data1
cam14,stairs 2,Gi0/14,/data1
cam15,counter 1,Gi0/15,/data2
cam16,counter 2,Gi0/16,/data3
---
night,segments_expected,segments_lost
2026-12-14,6720,0
2026-12-15,6720,0
2026-12-16,6720,0
2026-12-17,6720,0
2026-12-18,6720,0
2026-12-19,6720,88
2026-12-20,6720,110
---
2026-12-11 10:20 dana  log-rotate: keep 14 days instead of 7
2026-12-17 09:05 marco motion-index: 8 threads instead of 4 (faster indexing, CPU only, reads from /data1 cache)
2026-12-18 16:42 marco archive-sync: "30 5 * * * ionice -c3 archive-sync /data2 nas:/archive" -> "10 2 * * * archive-sync --verify /data2 nas:/archive" (finish before the morning shift)
2026-12-19 11:30 dana  health-report: send to the ops channel
---
2026-12-16 00:05:00 START log-rotate
2026-12-16 00:09:59 END   log-rotate status=0
2026-12-16 02:00:00 START motion-index
2026-12-16 02:35:55 END   motion-index status=0
2026-12-16 03:00:00 START db-backup
2026-12-16 03:04:23 END   db-backup status=0
2026-12-16 04:00:00 START health-report
2026-12-16 04:01:47 END   health-report status=0
2026-12-16 05:30:00 START archive-sync
2026-12-16 06:45:59 END   archive-sync status=0
2026-12-17 00:05:00 START log-rotate
2026-12-17 00:09:18 END   log-rotate status=0
2026-12-17 02:00:00 START motion-index
2026-12-17 02:35:18 END   motion-index status=0
2026-12-17 03:00:00 START db-backup
2026-12-17 03:04:27 END   db-backup status=0
2026-12-17 04:00:00 START health-report
2026-12-17 04:01:15 END   health-report status=0
2026-12-17 05:30:00 START archive-sync
2026-12-17 06:45:41 END   archive-sync status=0
2026-12-18 00:05:00 START log-rotate
2026-12-18 00:09:56 END   log-rotate status=0
2026-12-18 02:00:00 START motion-index
2026-12-18 02:35:42 END   motion-index status=0
2026-12-18 03:00:00 START db-backup
2026-12-18 03:04:52 END   db-backup status=0
2026-12-18 04:00:00 START health-report
2026-12-18 04:01:40 END   health-report status=0
2026-12-18 05:30:00 START archive-sync
2026-12-18 06:45:12 END   archive-sync status=0
2026-12-19 00:05:00 START log-rotate
2026-12-19 00:09:38 END   log-rotate status=0
2026-12-19 02:00:00 START motion-index
2026-12-19 02:10:00 START archive-sync
2026-12-19 02:35:54 END   motion-index status=0
2026-12-19 02:53:44 END   archive-sync status=0
2026-12-19 03:00:00 START db-backup
2026-12-19 03:04:22 END   db-backup status=0
2026-12-19 04:00:00 START health-report
2026-12-19 04:01:55 END   health-report status=0
2026-12-20 00:05:00 START log-rotate
2026-12-20 00:09:10 END   log-rotate status=0
2026-12-20 02:00:00 START motion-index
2026-12-20 02:10:00 START archive-s
````

## Qwen4



**run_command**

````
{"command":"head -5 recorder.log; echo ---; awk '{print $3}' recorder.log | sort | uniq -c; echo ---; grep -c ERROR recorder.log; grep ERROR recorder.log | head -20"}
````

**Tool result**

````
2026-12-20 00:01:02 INFO  cam05 segment 00:00 saved 14.7 MB in 0.38 s
2026-12-20 00:01:02 INFO  cam16 segment 00:00 saved 13.6 MB in 0.22 s
2026-12-20 00:01:03 INFO  cam08 segment 00:00 saved 13.8 MB in 0.34 s
2026-12-20 00:01:03 INFO  cam09 segment 00:00 saved 14.1 MB in 0.13 s
2026-12-20 00:01:03 INFO  cam12 segment 00:00 saved 12.6 MB in 0.25 s
---
    110 ERROR
   6507 INFO
    103 WARN
---
110
2026-12-20 02:15:32 ERROR cam12 segment 02:14 lost: write queue full
2026-12-20 02:15:34 ERROR cam08 segment 02:14 lost: write queue full
2026-12-20 02:15:35 ERROR cam15 segment 02:14 lost: write queue full
2026-12-20 02:16:33 ERROR cam08 segment 02:15 lost: write queue full
2026-12-20 02:16:34 ERROR cam12 segment 02:15 lost: write queue full
2026-12-20 02:16:36 ERROR cam05 segment 02:15 lost: write queue full
2026-12-20 02:17:31 ERROR cam12 segment 02:16 lost: write queue full
2026-12-20 02:17:32 ERROR cam15 segment 02:16 lost: write queue full
2026-12-20 02:17:34 ERROR cam03 segment 02:16 lost: write queue full
2026-12-20 02:18:36 ERROR cam05 segment 02:17 lost: write queue full
2026-12-20 02:18:36 ERROR cam08 segment 02:17 lost: write queue full
2026-12-20 02:18:39 ERROR cam15 segment 02:17 lost: write queue full
2026-12-20 02:19:31 ERROR cam15 segment 02:18 lost: write queue full
2026-12-20 02:19:32 ERROR cam03 segment 02:18 lost: write queue full
2026-12-20 02:19:34 ERROR cam05 segment 02:18 lost: write queue full
2026-12-20 02:19:39 ERROR cam08 segment 02:18 lost: write queue full
2026-12-20 02:20:34 ERROR cam08 segment 02:19 lost: write queue full
2026-12-20 02:20:35 ERROR cam03 segment 02:19 lost: write queue full
2026-12-20 02:20:35 ERROR cam15 segment 02:19 lost: write queue full
2026-12-20 02:21:37 ERROR cam03 segment 02:20 lost: write queue full

[exit code 0]
````

## Qwen4

> Note daily_summary says 110 lost for 2026-12-20, matching 110 ERROR. But careful — maybe some ERRORs are unrelated (different cause). Let's group.



**run_command**

````
{"command":"grep ERROR recorder.log | sed 's/.*lost: //' | sort | uniq -c; echo ---; grep ERROR recorder.log | awk '{print $4, $NF}' | sort | uniq -c; echo ---; grep ERROR recorder.log | awk '{split($0,a,\"lost: \"); print a[2]}' | sort | uniq -c"}
````

**Tool result**

````
      2 no stream
    108 write queue full
---
     20 cam03 full
     22 cam05 full
     21 cam08 full
      2 cam11 stream
     22 cam12 full
     23 cam15 full
---
      2 no stream
    108 write queue full

[exit code 0]
````

## Qwen4



**run_command**

````
{"command":"grep \"no stream\" recorder.log; echo ---; grep ERROR recorder.log | grep \"no stream\" -A0 ; echo ---; grep ERROR recorder.log | grep \"write queue full\" | awk '{print $4}' | sort -u; echo ---; grep ERROR recorder.log | grep \"write queue\" | sed -E 's/.*segment ([0-9:]+).*/\\1/' | sort | sed -n '1p;$p'; echo ---; grep ERROR recorder.log|grep \"write queue\"|awk '{print $4}'|sort|uniq -c"}
````

**Tool result**

````
2026-12-20 03:33:05 ERROR cam11 segment 03:32 lost: no stream
2026-12-20 03:34:08 ERROR cam11 segment 03:33 lost: no stream
---
2026-12-20 03:33:05 ERROR cam11 segment 03:32 lost: no stream
2026-12-20 03:34:08 ERROR cam11 segment 03:33 lost: no stream
---
cam03
cam05
cam08
cam12
cam15
---
02:14
02:51
---
     20 cam03
     22 cam05
     21 cam08
     22 cam12
     23 cam15

[exit code 0]
````

## Qwen4

> 108 write queue full segments, times 02:14..02:51. Cameras cam03, cam05, cam08, cam12, cam15 — all /data2. Volume /data2. Culprit: archive-sync changed 2026-12-18 to run at 02:10 with --verify on /data2. But archive-sync ran 02:10–02:53, matches.
> 
> Unrelated: cam11 no stream 2 segments — check kernel/switch log for cause (switch port Gi0/11 flapping?).
> 
> Let me verify per-minute counts and check the disk.log await, and whether missing segments = exactly those lost (some segments might be missing entirely without a log line). Let's check expected count: 16 cameras × 301 minutes (00:00 to 07:00 inclusive = 301 segments)? Daily summary says 6720 expected per night = 16 × 420 minutes (00:00–06:59). Hmm, recorder.log covers 00:00 to 07:00. 6507 INFO + 103 WARN + 110 ERROR = 6720. Good, so all segments logged. Lost = 110, matching daily summary.
> 
> Main incident: 108, unrelated 2.
> 
> Check switch/kernel logs.



**run_command**

````
{"command":"grep -iE \"cam11|Gi0/11|Gi0/1[1-5]|flap|down\" switch.log | head -20; echo === ; grep -iE \"data2|error|fail|oom|ext4|io\" kernel.log | head -20"}
````

**Tool result**

````
2026-12-20 00:20:35 Gi0/11 PoE draw 6.1 W
2026-12-20 00:32:10 Gi0/15 PoE draw 7.4 W
2026-12-20 00:33:20 Gi0/15 LLDP neighbour refreshed
2026-12-20 00:43:40 Gi0/12 PoE draw 6.1 W
2026-12-20 00:48:45 Gi0/12 LLDP neighbour refreshed
2026-12-20 00:53:05 Gi0/15 LLDP neighbour refreshed
2026-12-20 00:55:15 Gi0/12 PoE draw 6.1 W
2026-12-20 00:58:25 Gi0/12 LLDP neighbour refreshed
2026-12-20 01:00:30 Gi0/11 LLDP neighbour refreshed
2026-12-20 01:15:00 Gi0/14 PoE draw 7.4 W
2026-12-20 01:25:25 Gi0/14 LLDP neighbour refreshed
2026-12-20 01:27:45 Gi0/13 PoE draw 6.1 W
2026-12-20 01:31:50 Gi0/13 PoE draw 7.4 W
2026-12-20 01:37:25 Gi0/7 link down
2026-12-20 01:37:35 Gi0/13 PoE draw 6.1 W
2026-12-20 01:48:45 Gi0/13 PoE draw 7.4 W
2026-12-20 01:51:00 Gi0/14 PoE draw 7.4 W
2026-12-20 01:58:10 Gi0/14 PoE draw 6.1 W
2026-12-20 01:59:15 Gi0/11 PoE draw 6.1 W
2026-12-20 02:12:25 Gi0/15 LLDP neighbour refreshed
===

[exit code 0]
````

## Qwen4



**run_command**

````
{"command":"grep \"link down\" switch.log; echo ===; grep -iE \"cam11|link\" switch.log | grep -iE \"down|up\" ; echo ===; grep -iE \"03:3\" kernel.log | head; echo ===; tail -30 kernel.log"}
````

**Tool result**

````
2026-12-20 01:37:25 Gi0/7 link down
2026-12-20 03:31:35 Gi0/11 link down
===
2026-12-20 01:37:25 Gi0/7 link down
2026-12-20 01:37:30 Gi0/7 link up 100 Mb/s
2026-12-20 03:31:35 Gi0/11 link down
2026-12-20 03:33:40 Gi0/11 link up 100 Mb/s
2026-12-20 03:33:45 Gi0/11 device cam11 rebooted after automatic firmware update 4.2.1
===
2026-12-20 03:32:45 kernel: usb 1-4: new high-speed USB device number 7
2026-12-20 03:33:55 kernel: thermal: core temperature normal
2026-12-20 03:35:27 kernel: perf: interrupt took too long, lowering sample rate
===
2026-12-20 05:36:59 kernel: thermal: core temperature normal
2026-12-20 05:39:56 kernel: docker0: port 2 entered forwarding state
2026-12-20 05:41:10 kernel: thermal: core temperature normal
2026-12-20 05:46:08 kernel: thermal: core temperature normal
2026-12-20 05:50:14 kernel: docker0: port 2 entered forwarding state
2026-12-20 05:51:46 kernel: perf: interrupt took too long, lowering sample rate
2026-12-20 05:54:56 kernel: docker0: port 2 entered forwarding state
2026-12-20 05:58:26 kernel: thermal: core temperature normal
2026-12-20 06:01:10 kernel: audit: backlog limit ok
2026-12-20 06:07:34 kernel: audit: backlog limit ok
2026-12-20 06:07:03 kernel: perf: interrupt took too long, lowering sample rate
2026-12-20 06:08:14 kernel: audit: backlog limit ok
2026-12-20 06:13:24 kernel: audit: backlog limit ok
2026-12-20 06:21:21 kernel: audit: backlog limit ok
2026-12-20 06:21:51 kernel: perf: interrupt took too long, lowering sample rate
2026-12-20 06:31:58 kernel: docker0: port 2 entered forwarding state
2026-12-20 06:33:26 kernel: audit: backlog limit ok
2026-12-20 06:35:46 kernel: thermal: core temperature normal
2026-12-20 06:36:25 kernel: audit: backlog limit ok
2026-12-20 06:36:36 kernel: audit: backlog limit ok
2026-12-20 06:38:00 kernel: perf: interrupt took too long, lowering sample rate
2026-12-20 06:41:46 kernel: thermal: core temperature normal
2026-12-20 06:42:22 kernel: thermal: core temperature normal
2026-12-20 06:46:25 kernel: docker0: port 2 entered forwarding state
2026-12-20 06:49:54 kernel: thermal: core temperature normal
2026-12-20 06:50:46 kernel: docker0: port 2 entered forwarding state
2026-12-20 06:50:33 kernel: perf: interrupt took too long, lowering sample rate
2026-12-20 06:51:38 kernel: audit: backlog limit ok
2026-12-20 06:51:39 kernel: docker0: port 2 entered forwarding state
2026-12-20 06:55:10 kernel: thermal: core temperature normal

[exit code 0]
````

## Qwen4

> cam11 (Gi0/11) firmware reboot → unrelated 2 segments.
> 
> Now verify /data2 volume for all 5 cameras: cam03 /data2, cam05 /data2, cam08 /data2, cam12 /data2, cam15 /data2. Yes. Check disk.log for /data2 await spike 02:10–02:53.
> 
> Also check archive-sync on other nights: 2026-12-19 also ran 02:10 but only 88 lost that night? Wait daily summary 2026-12-19: 88 lost. Hmm, that's the same night change (2026-12-18 16:42). But cron.log only covers 5 nights: 16-20. On 12-19 archive-sync ran 02:10–02:53 too — and 88 lost. But we only have recorder log for 12-20. Hmm, but daily summary says 88 on 19th. Interesting but we can't analyze. Actually maybe the 12-19 loss is a different reason? We can't tell. The question asks about night of 2026-12-20 recorder.log. Fine.
> 
> Wait — is the culprit maybe archive-sync, or the motion-index change (12-17)? motion-index reads from /data1 cache, 8 threads. Check disk.log for /data1 vs /data2 await.



**run_command**

````
{"command":"head -3 disk.log; echo ===; awk '{print $3}' disk.log | sort | uniq -c | head; echo ===; awk '$3==\"/data2\"{split($2,t,\":\"); h=t[1]\":\"t[2]; s[h]+=$4; n[h]++} END{for(k in s) print k, s[k]/n[k]}' disk.log | sort | head -80"}
````

**Tool result**

````
2026-12-20 00:00:00 sda /data1 util=9% await=6ms throughput=1.6MB/s
2026-12-20 00:00:00 sdb /data2 util=10% await=4ms throughput=1.9MB/s
2026-12-20 00:00:00 sdc /data3 util=9% await=5ms throughput=1.4MB/s
===
    420 sda
    420 sdb
    420 sdc
===

[exit code 0]
````

## Qwen4



**run_command**

````
{"command":"awk '$3==\"sdb\"' disk.log | sed -E 's/.*(2026[^ ]* [0-9]{2}:[0-9]{2}).*util=([0-9]+)% await=([0-9]+)ms.*/\\1 util=\\2 await=\\3/' | awk '$3+0>=0' | awk -F'await=' '{split($2,a,\" \"); print $0}' | awk '{split($3,a,\"=\"); if(a[2]+0>50) print}' | head -60"}
````

**Tool result**

````
2026-12-20 02:10 util=99 await=1662
2026-12-20 02:11 util=99 await=1140
2026-12-20 02:12 util=99 await=2111
2026-12-20 02:13 util=100 await=1530
2026-12-20 02:14 util=99 await=2525
2026-12-20 02:15 util=99 await=1406
2026-12-20 02:16 util=99 await=1578
2026-12-20 02:17 util=99 await=1569
2026-12-20 02:18 util=99 await=1520
2026-12-20 02:19 util=100 await=1050
2026-12-20 02:20 util=99 await=2264
2026-12-20 02:21 util=98 await=2292
2026-12-20 02:22 util=98 await=1873
2026-12-20 02:23 util=99 await=1708
2026-12-20 02:24 util=99 await=1281
2026-12-20 02:25 util=99 await=1264
2026-12-20 02:26 util=98 await=1017
2026-12-20 02:27 util=98 await=2054
2026-12-20 02:28 util=100 await=2029
2026-12-20 02:29 util=99 await=2491
2026-12-20 02:30 util=99 await=1750
2026-12-20 02:31 util=99 await=1708
2026-12-20 02:32 util=98 await=1583
2026-12-20 02:33 util=99 await=1963
2026-12-20 02:34 util=99 await=1720
2026-12-20 02:35 util=99 await=2337
2026-12-20 02:36 util=99 await=1359
2026-12-20 02:37 util=100 await=1179
2026-12-20 02:38 util=100 await=1108
2026-12-20 02:39 util=100 await=974
2026-12-20 02:40 util=99 await=2384
2026-12-20 02:41 util=98 await=2532
2026-12-20 02:42 util=99 await=1351
2026-12-20 02:43 util=99 await=1761
2026-12-20 02:44 util=98 await=1620
2026-12-20 02:45 util=99 await=1900
2026-12-20 02:46 util=99 await=1136
2026-12-20 02:47 util=100 await=1913
2026-12-20 02:48 util=99 await=1212
2026-12-20 02:49 util=99 await=2507
2026-12-20 02:50 util=100 await=2042
2026-12-20 02:51 util=99 await=1687
2026-12-20 02:52 util=99 await=1056
2026-12-20 02:53 util=99 await=1220

[exit code 0]
````

## Qwen4

> /data2 saturated 02:10–02:53, matching archive-sync window exactly (02:10–02:53:34). Culprit: archive-sync.
> 
> Check /data1 and /data3 to be sure no other saturation.
> 
> Also verify per-camera missing minutes: are there gaps in each camera's segments? Each camera should have 420 segments. Let's count.



**run_command**

````
{"command":"awk '{split($0,a,\"await=\"); split(a[2],b,\"ms\"); print $3, b[1]}' disk.log | awk '$2>50 && $1!=\"sdb\"' | head; echo === ; awk '{print $5}' recorder.log | sort | uniq -c | sort -k2 ; echo ===; grep ERROR recorder.log | grep \"write queue\" | sed -E 's/.*ERROR (cam[0-9]+) segment ([0-9:]+).*/\\1 \\2/' | sort | awk '{c[$1]++; if(!(($1) in f)||$2<f[$1])f[$1]=$2; if($2>l[$1])l[$1]=$2} END{for(k in c) print k,c[k],f[k],l[k]}' | sort"}
````

**Tool result**

````
===
   6720 segment
===
cam03 20 02:16 02:51
cam05 22 02:15 02:50
cam08 21 02:14 02:50
cam12 22 02:14 02:49
cam15 23 02:14 02:51

[exit code 0]
````

## Qwen4

> Total 108. first 02:14, last 02:51.
> 
> Check cam11 segments count: 418? Let's verify each camera count = 420 including WARN/ERROR lines.
> 
> Also confirm cam11 lost segments 03:32, 03:33 → unrelated 2.
> 
> Let me verify per-camera counts.



**run_command**

````
{"command":"awk '{print $5}' recorder.log | sort | uniq -c | sort -k2 | tr -s ' '"}
````

**Tool result**

````
 6720 segment

[exit code 0]
````

## Qwen4



**run_command**

````
{"command":"awk '{for(i=1;i<=NF;i++) if($i==\"cam\") print $(i+1)}' recorder.log | sort | uniq -c | tr -s ' '"}
````

**Tool result**

````

[exit code 0]
````

## Qwen4



**run_command**

````
{"command":"awk 'NF>=6' recorder.log | head -2; awk '{print $4}' recorder.log | sort | uniq -c | tr -s ' '"}
````

**Tool result**

````
2026-12-20 00:01:02 INFO  cam05 segment 00:00 saved 14.7 MB in 0.38 s
2026-12-20 00:01:02 INFO  cam16 segment 00:00 saved 13.6 MB in 0.22 s
 420 cam01
 420 cam02
 420 cam03
 420 cam04
 420 cam05
 420 cam06
 420 cam07
 420 cam08
 420 cam09
 420 cam10
 420 cam11
 420 cam12
 420 cam13
 420 cam14
 420 cam15
 420 cam16

[exit code 0]
````

## Qwen4

> Good. Now write report.json.
> 
> Also note motion-index (12-17 change, 8 threads on /data1) is a decoy — check /data1 await normal, confirmed no >50.
> 
> Recommendation: revert archive-sync to a low-impact schedule outside recording peak (e.g., 05:30 with ionice -c3) or throttle/throttle its I/O.
> 
> Write report.



**write_file**

````
{"path":"report.json","content":"{\n  \"affected_cameras\": [\"cam03\", \"cam05\", \"cam08\", \"cam12\", \"cam15\"],\n  \"lost_segments\": 108,\n  \"first_lost\": \"02:14\",\n  \"last_lost\": \"02:51\",\n  \"volume\": \"/data2\",\n  \"culprit_job\": \"archive-sync\",\n  \"change_date\": \"2026-12-18\",\n  \"unrelated_lost_segments\": 2,\n  \"recommendation\": \"Move archive-sync back out of the recording window and keep it I/O-throttled (e.g. 05:30 with ionice -c3 and a rate limit) so its /data2 verification pass cannot saturate the volume.\"\n}\n"}
````

**Tool result**

````
wrote 469 bytes to report.json

````

## Qwen4



**run_command**

````
{"command":"python3 -c \"import json;print(json.load(open('report.json')))\""}
````

**Tool result**

````
{'affected_cameras': ['cam03', 'cam05', 'cam08', 'cam12', 'cam15'], 'lost_segments': 108, 'first_lost': '02:14', 'last_lost': '02:51', 'volume': '/data2', 'culprit_job': 'archive-sync', 'change_date': '2026-12-18', 'unrelated_lost_segments': 2, 'recommendation': 'Move archive-sync back out of the recording window and keep it I/O-throttled (e.g. 05:30 with ionice -c3 and a rate limit) so its /data2 verification pass cannot saturate the volume.'}

[exit code 0]
````

## Qwen4

**Summary of the incident (night of 2026-12-20)**

- **What happened:** From 02:10 to 02:53 the `archive-sync` job ran on `/data2` with `--verify`. During exactly that window `disk.log` shows `sdb /data2` at 98–100 % util with await times of 1000–2500 ms (baseline ~4 ms); `/data1` and `/data3` stayed normal. The recorder's write queue on `/data2` filled and segments were dropped.
- **Victims:** the five cameras whose volume is `/data2` — cam03, cam05, cam08, cam12, cam15 — lost **108** one-minute segments between **02:14** and **02:51** (all "write queue full"). Every camera logged its full 420 segments, and the 110 ERROR lines match `daily_summary.csv`'s 110 losses for that night.
- **Cause/change:** `crontab_changes.log` shows marco moved `archive-sync` on **2026-12-18** from `05:30 … ionice -c3` to `10 2 * * * archive-sync --verify` — dropping the idle-I/O scheduling and pushing the heavy verify pass into the recording window. The 12-17 `motion-index` change is a red herring (it only touches `/data1`, which never got busy).
- **Unrelated losses:** 2 segments (cam11, 03:32–03:33, "no stream") caused by cam11's switch port Gi0/11 dropping at 03:31:35 while the camera rebooted after an automatic firmware update 4.2.1 — a different cause and different volume.

Fix: restore `archive-sync` to the low-priority, off-peak schedule (e.g. 05:30 with `ionice -c3`) and rate-limit its verification I/O so it can't saturate `/data2`.

