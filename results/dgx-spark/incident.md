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

> Let me start by inspecting the folder.



**run_command**

````
{"command": "ls -la && cat README.md"}
````

**Tool result**

````
total 604
drwx------ 2 1000 1000   4096 Dec 29 07:12 .
drwxr-xr-x 1    0    0   4096 Dec 29 07:12 ..
-rw-rw-r-- 1 1000 1000    759 Dec 29 07:12 README.md
-rw-rw-r-- 1 1000 1000    534 Dec 29 07:12 cameras.csv
-rw-rw-r-- 1 1000 1000   2135 Dec 29 07:12 cron.log
-rw-rw-r-- 1 1000 1000    422 Dec 29 07:12 crontab_changes.log
-rw-rw-r-- 1 1000 1000    167 Dec 29 07:12 daily_summary.csv
-rw-rw-r-- 1 1000 1000  86673 Dec 29 07:12 disk.log
-rw-rw-r-- 1 1000 1000  11087 Dec 29 07:12 kernel.log
-rw-rw-r-- 1 1000 1000 471626 Dec 29 07:12 recorder.log
-rw-rw-r-- 1 1000 1000  10024 Dec 29 07:12 switch.log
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

> Let me look at all the small files first.



**run_command**

````
{"command": "cat cameras.csv; echo ---; cat daily_summary.csv; echo ---; cat cron.log; echo ---; cat crontab_changes.log"}
````

**run_command**

````
{"command": "head -20 recorder.log; echo ---; wc -l recorder.log; echo ---; head -20 disk.log; wc -l disk.log"}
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
2026-12-20 02:10:00 START archive-sync
2026-12-20 02:35:12 END   motion-index status=0
2026-12-20 02:53:34 END   archive-sync status=0
2026-12-20 03:00:00 START db-backup
2026-12-20 03:04:53 END   db-backup status=0
2026-12-20 04:00:00 START health-report
2026-12-20 04:01:33 END   health-report status=0
---
2026-12-11 10:20 dana  log-rotate: keep 14 days instead of 7
2026-12-17 09:05 marco motion-index: 8 threads instead of 4 (faster indexing, CPU only, rea
````

**Tool result**

````
2026-12-20 00:01:02 INFO  cam05 segment 00:00 saved 14.7 MB in 0.38 s
2026-12-20 00:01:02 INFO  cam16 segment 00:00 saved 13.6 MB in 0.22 s
2026-12-20 00:01:03 INFO  cam08 segment 00:00 saved 13.8 MB in 0.34 s
2026-12-20 00:01:03 INFO  cam09 segment 00:00 saved 14.1 MB in 0.13 s
2026-12-20 00:01:03 INFO  cam12 segment 00:00 saved 12.6 MB in 0.25 s
2026-12-20 00:01:03 INFO  cam13 segment 00:00 saved 15.1 MB in 0.24 s
2026-12-20 00:01:05 INFO  cam04 segment 00:00 saved 13.8 MB in 0.20 s
2026-12-20 00:01:05 INFO  cam07 segment 00:00 saved 12.7 MB in 0.16 s
2026-12-20 00:01:05 INFO  cam15 segment 00:00 saved 13.9 MB in 0.21 s
2026-12-20 00:01:07 INFO  cam03 segment 00:00 saved 12.7 MB in 0.25 s
2026-12-20 00:01:07 INFO  cam11 segment 00:00 saved 14.6 MB in 0.42 s
2026-12-20 00:01:08 INFO  cam01 segment 00:00 saved 13.1 MB in 0.25 s
2026-12-20 00:01:08 INFO  cam02 segment 00:00 saved 13.2 MB in 0.22 s
2026-12-20 00:01:08 INFO  cam06 segment 00:00 saved 15.0 MB in 0.30 s
2026-12-20 00:01:08 INFO  cam10 segment 00:00 saved 14.7 MB in 0.34 s
2026-12-20 00:01:09 INFO  cam14 segment 00:00 saved 14.3 MB in 0.48 s
2026-12-20 00:02:01 INFO  cam01 segment 00:01 saved 13.9 MB in 0.13 s
2026-12-20 00:02:01 INFO  cam08 segment 00:01 saved 14.1 MB in 0.19 s
2026-12-20 00:02:02 INFO  cam04 segment 00:01 saved 12.9 MB in 0.39 s
2026-12-20 00:02:03 INFO  cam05 segment 00:01 saved 13.9 MB in 0.23 s
---
6720 recorder.log
---
2026-12-20 00:00:00 sda /data1 util=9% await=6ms throughput=1.6MB/s
2026-12-20 00:00:00 sdb /data2 util=10% await=4ms throughput=1.9MB/s
2026-12-20 00:00:00 sdc /data3 util=9% await=5ms throughput=1.4MB/s
2026-12-20 00:01:00 sda /data1 util=12% await=2ms throughput=1.2MB/s
2026-12-20 00:01:00 sdb /data2 util=12% await=3ms throughput=1.3MB/s
2026-12-20 00:01:00 sdc /data3 util=13% await=5ms throughput=1.7MB/s
2026-12-20 00:02:00 sda /data1 util=15% await=3ms throughput=1.8MB/s
2026-12-20 00:02:00 sdb /data2 util=9% await=6ms throughput=1.6MB/s
2026-12-20 00:02:00 sdc /data3 util=6% await=2ms throughput=1.1MB/s
2026-12-20 00:03:00 sda /data1 util=13% await=2ms throughput=1.0MB/s
2026-12-20 00:03:00 sdb /data2 util=7% await=2ms throughput=1.3MB/s
2026-12-20 00:03:00 sdc /data3 util=11% await=2ms throughput=1.6MB/s
2026-12-20 00:04:00 sda /data1 util=13% await=4ms throughput=1.8MB/s
2026-12-20 00:04:00 sdb /data2 util=11% await=3ms throughput=1.1MB/s
2026-12-20 00:04:00 sdc /data3 util=9% await=4ms throughput=1.4MB/s
2026-12-20 00:05:00 sda /data1 util=13% await=1ms throughput=1.5MB/s
2026-12-20 00:05:00 sdb /data2 util=15% await=4ms throughput=1.7MB/s
2026-12-20 00:05:00 sdc /data3 util=11% await=4ms throughput=1.5MB/s
2026-12-20 00:06:00 sda /data1 util=8% await=2ms throughput=1.5MB/s
2026-12-20 00:06:00 sdb /data2 util=11% await=2ms throughput=1.8MB/s
1260 disk.log

[exit code 0]
````

## Qwen4

> Key facts so far:
> - 16 cameras, 6720 segments expected (16 cams × 420 minutes = 6720). Night 2026-12-20 had 110 lost segments.
> - Recorder log covers 2026-12-20 00:00 to 07:00 (420 minutes × 16 = 6720 lines).
> - Crontab changes:
>   - 2026-12-18: archive-sync changed from "30 5 * * *" to "10 2 * * *" with --verify, moving it to 02:10 overlapping motion-index (02:00). Both read from... motion-index reads /data1 cache. archive-sync reads /data2 and syncs to nas:/archive. Hmm, the change moved archive-sync to 02:10 which overlaps motion-index. The main incident: cameras lost segments because of it — probably archive-sync + motion-index saturating disk(s).
>   - 2026-12-17: motion-index 8 threads instead of 4, CPU only, reads /data1 cache.
>   - 2026-12-19: 88 lost segments on 12-19 — unrelated? Possibly caused by something else (e.g., network switch or disk). But the question asks about 2026-12-20 night only... "unrelated_lost_segments": number of segments lost that night for a different reason. So within 12-20, 110 total lost; main incident some number, unrelated some number. 110 - main = unrelated.
> 
> Let me examine recorder.log for ERROR lines on 12-20, disk.log for high await periods, kernel.log, switch.log.



**run_command**

````
{"command": "grep ERROR recorder.log | head -50; echo ---; grep -c ERROR recorder.log; echo ---; grep ERROR recorder.log | awk '{print $1}' | sort | uniq -c"}
````

**run_command**

````
{"command": "cat kernel.log"}
````

**Tool result**

````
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
2026-12-20 02:21:38 ERROR cam12 segment 02:20 lost: write queue full
2026-12-20 02:22:31 ERROR cam12 segment 02:21 lost: write queue full
2026-12-20 02:22:39 ERROR cam08 segment 02:21 lost: write queue full
2026-12-20 02:23:34 ERROR cam08 segment 02:22 lost: write queue full
2026-12-20 02:23:34 ERROR cam12 segment 02:22 lost: write queue full
2026-12-20 02:23:34 ERROR cam15 segment 02:22 lost: write queue full
2026-12-20 02:23:35 ERROR cam05 segment 02:22 lost: write queue full
2026-12-20 02:24:37 ERROR cam05 segment 02:23 lost: write queue full
2026-12-20 02:25:31 ERROR cam08 segment 02:24 lost: write queue full
2026-12-20 02:25:33 ERROR cam03 segment 02:24 lost: write queue full
2026-12-20 02:25:35 ERROR cam05 segment 02:24 lost: write queue full
2026-12-20 02:25:36 ERROR cam12 segment 02:24 lost: write queue full
2026-12-20 02:26:32 ERROR cam03 segment 02:25 lost: write queue full
2026-12-20 02:26:32 ERROR cam05 segment 02:25 lost: write queue full
2026-12-20 02:26:34 ERROR cam08 segment 02:25 lost: write queue full
2026-12-20 02:26:34 ERROR cam15 segment 02:25 lost: write queue full
2026-12-20 02:26:36 ERROR cam12 segment 02:25 lost: write queue full
2026-12-20 02:27:36 ERROR cam12 segment 02:26 lost: write queue full
2026-12-20 02:28:35 ERROR cam05 segment 02:27 lost: write queue full
2026-12-20 02:28:38 ERROR cam08 segment 02:27 lost: write queue full
2026-12-20 02:28:38 ERROR cam15 segment 02:27 lost: write queue full
2026-12-20 02:29:32 ERROR cam03 segment 02:28 lost: write queue full
2026-12-20 02:29:32 ERROR cam08 segment 02:28 lost: write queue full
2026-12-20 02:30:31 ERROR cam05 s
````

**Tool result**

````
2026-12-20 00:01:44 kernel: docker0: port 2 entered forwarding state
2026-12-20 00:07:36 kernel: docker0: port 2 entered forwarding state
2026-12-20 00:07:29 kernel: perf: interrupt took too long, lowering sample rate
2026-12-20 00:09:53 kernel: audit: backlog limit ok
2026-12-20 00:10:30 kernel: audit: backlog limit ok
2026-12-20 00:12:33 kernel: audit: backlog limit ok
2026-12-20 00:14:05 kernel: audit: backlog limit ok
2026-12-20 00:25:32 kernel: thermal: core temperature normal
2026-12-20 00:26:58 kernel: thermal: core temperature normal
2026-12-20 00:31:51 kernel: docker0: port 2 entered forwarding state
2026-12-20 00:32:46 kernel: docker0: port 2 entered forwarding state
2026-12-20 00:37:42 kernel: docker0: port 2 entered forwarding state
2026-12-20 00:39:15 kernel: perf: interrupt took too long, lowering sample rate
2026-12-20 00:40:07 kernel: thermal: core temperature normal
2026-12-20 00:47:44 kernel: perf: interrupt took too long, lowering sample rate
2026-12-20 00:48:12 kernel: docker0: port 2 entered forwarding state
2026-12-20 00:49:08 kernel: docker0: port 2 entered forwarding state
2026-12-20 00:50:53 kernel: thermal: core temperature normal
2026-12-20 00:52:17 kernel: audit: backlog limit ok
2026-12-20 00:54:35 kernel: audit: backlog limit ok
2026-12-20 00:54:33 kernel: perf: interrupt took too long, lowering sample rate
2026-12-20 00:54:41 kernel: thermal: core temperature normal
2026-12-20 00:58:06 kernel: perf: interrupt took too long, lowering sample rate
2026-12-20 01:00:11 kernel: thermal: core temperature normal
2026-12-20 01:06:50 kernel: docker0: port 2 entered forwarding state
2026-12-20 01:06:45 kernel: perf: interrupt took too long, lowering sample rate
2026-12-20 01:07:45 kernel: thermal: core temperature normal
2026-12-20 01:09:04 kernel: perf: interrupt took too long, lowering sample rate
2026-12-20 01:09:06 kernel: perf: interrupt took too long, lowering sample rate
2026-12-20 01:10:32 kernel: docker0: port 2 entered forwarding state
2026-12-20 01:12:29 kernel: docker0: port 2 entered forwarding state
2026-12-20 01:13:18 kernel: docker0: port 2 entered forwarding state
2026-12-20 01:15:18 kernel: audit: backlog limit ok
2026-12-20 01:15:37 kernel: perf: interrupt took too long, lowering sample rate
2026-12-20 01:19:17 kernel: perf: interrupt took too long, lowering sample rate
2026-12-20 01:24:02 kernel: thermal: core temperature normal
2026-12-20 01:25:06 kernel: docker0: port 2 entered forwarding state
2026-12-20 01:25:44 kernel: docker0: port 2 entered forwarding state
2026-12-20 01:26:36 kernel: audit: backlog limit ok
2026-12-20 01:30:45 kernel: docker0: port 2 entered forwarding state
2026-12-20 01:32:17 kernel: thermal: core temperature normal
2026-12-20 01:32:20 kernel: thermal: core temperature normal
2026-12-20 01:33:07 kernel: perf: interrupt took too long, lowering sample rate
2026-12-20 01:37:53 kernel: eth0: link partner renegotiated flow control
2026-12-20 01:38:17 kernel: perf: interrupt took too lo
````

## Qwen4

> 110 ERROR lines total. Let me check the distinct reasons for the losses. First ERRORs shown are "write queue full" for cam03, cam05, cam08, cam12, cam15 — all on /data2 (per cameras.csv: cam03 /data2, cam05 /data2, cam08 /data2, cam12 /data2, cam15 /data2). Interesting — all /data2 cameras. The kernel log says "task recorder blocked for more than 120 seconds, waiting on sdb" (sdb = /data2). So main incident: /data2 volume, write queue full, caused by archive-sync (moved to 02:10, overlapping motion-index, with --verify which reads /data2) — archive-sync runs 02:10 to 02:53. Losses from 02:14 to... let's see.
> 
> Let me count error reasons and cameras, and check WARN lines and other losses.



**run_command**

````
{"command": "grep ERROR recorder.log | sed 's/.*lost: //' | sort | uniq -c; echo ---; grep ERROR recorder.log | awk '{print $3}' | sort | uniq -c; echo ---; grep ERROR recorder.log | awk '{print $6}' | sort | uniq -c | head -30; echo ---; grep -E \"WARN\" recorder.log | sed 's/.*saved.*//' | head; grep WARN recorder.log | awk '{$1=\"\";$2=\"\";print}' | sort | uniq -c | sort -rn | head"}
````

**Tool result**

````
      2 no stream
    108 write queue full
---
    110 ERROR
---
      3 02:14
      3 02:15
      3 02:16
      3 02:17
      4 02:18
      3 02:19
      2 02:20
      2 02:21
      4 02:22
      1 02:23
      4 02:24
      5 02:25
      1 02:26
      3 02:27
      2 02:28
      2 02:29
      3 02:30
      2 02:31
      4 02:32
      3 02:33
      3 02:34
      2 02:35
      2 02:36
      1 02:37
      5 02:38
      3 02:39
      4 02:40
      3 02:41
      2 02:42
      2 02:43
---










      1   WARN cam15 segment 02:52 saved 14.0 MB in 28.58 s, slow write
      1   WARN cam15 segment 02:47 saved 15.1 MB in 12.27 s, slow write
      1   WARN cam15 segment 02:43 saved 13.5 MB in 11.90 s, slow write
      1   WARN cam15 segment 02:42 saved 14.6 MB in 21.75 s, slow write
      1   WARN cam15 segment 02:40 saved 13.7 MB in 17.44 s, slow write
      1   WARN cam15 segment 02:33 saved 14.4 MB in 21.39 s, slow write
      1   WARN cam15 segment 02:31 saved 12.8 MB in 12.81 s, slow write
      1   WARN cam15 segment 02:30 saved 13.7 MB in 18.70 s, slow write
      1   WARN cam15 segment 02:29 saved 14.3 MB in 27.94 s, slow write
      1   WARN cam15 segment 02:28 saved 12.7 MB in 27.54 s, slow write

[exit code 0]
````

## Qwen4

> 108 "write queue full" and 2 "no stream". The "no stream" ones are likely the unrelated losses (2 segments). Let me check those.
> 
> Also need to determine: are all 108 write-queue-full losses on /data2 cameras? Let me check the cameras involved and the time range.



**run_command**

````
{"command": "grep ERROR recorder.log | grep \"no stream\"; echo ---; grep ERROR recorder.log | grep \"write queue full\" | awk '{print $3}' | sort | uniq -c; echo ---; grep ERROR recorder.log | grep \"write queue full\" | awk '{print $6}' | sort | uniq -c | tail -15; echo ---; grep -n \"switch\" switch.log | head; head -30 switch.log"}
````

**Tool result**

````
2026-12-20 03:33:05 ERROR cam11 segment 03:32 lost: no stream
2026-12-20 03:34:08 ERROR cam11 segment 03:33 lost: no stream
---
    108 ERROR
---
      1 02:37
      5 02:38
      3 02:39
      4 02:40
      3 02:41
      2 02:42
      2 02:43
      4 02:44
      4 02:45
      1 02:46
      3 02:47
      4 02:48
      2 02:49
      4 02:50
      2 02:51
---
2026-12-20 00:00:00 Gi0/6 PoE draw 7.4 W
2026-12-20 00:01:05 Gi0/6 PoE draw 7.4 W
2026-12-20 00:10:10 Gi0/4 LLDP neighbour refreshed
2026-12-20 00:16:15 Gi0/4 LLDP neighbour refreshed
2026-12-20 00:16:20 Gi0/3 PoE draw 7.4 W
2026-12-20 00:17:25 Gi0/4 LLDP neighbour refreshed
2026-12-20 00:17:30 Gi0/9 PoE draw 6.1 W
2026-12-20 00:20:35 Gi0/11 PoE draw 6.1 W
2026-12-20 00:21:40 Gi0/2 PoE draw 6.1 W
2026-12-20 00:24:45 Gi0/8 PoE draw 7.4 W
2026-12-20 00:26:50 Gi0/10 PoE draw 7.4 W
2026-12-20 00:27:55 Gi0/5 PoE draw 6.1 W
2026-12-20 00:29:00 Gi0/7 PoE draw 6.1 W
2026-12-20 00:30:05 Gi0/8 PoE draw 7.4 W
2026-12-20 00:32:10 Gi0/15 PoE draw 7.4 W
2026-12-20 00:32:15 Gi0/2 PoE draw 6.1 W
2026-12-20 00:33:20 Gi0/15 LLDP neighbour refreshed
2026-12-20 00:35:25 Gi0/8 PoE draw 6.1 W
2026-12-20 00:40:30 Gi0/9 PoE draw 6.1 W
2026-12-20 00:43:35 Gi0/10 PoE draw 7.4 W
2026-12-20 00:43:40 Gi0/12 PoE draw 6.1 W
2026-12-20 00:48:45 Gi0/12 LLDP neighbour refreshed
2026-12-20 00:50:50 Gi0/4 PoE draw 7.4 W
2026-12-20 00:52:55 Gi0/6 LLDP neighbour refreshed
2026-12-20 00:53:00 Gi0/7 PoE draw 7.4 W
2026-12-20 00:53:05 Gi0/15 LLDP neighbour refreshed
2026-12-20 00:55:10 Gi0/5 PoE draw 7.4 W
2026-12-20 00:55:15 Gi0/12 PoE draw 6.1 W
2026-12-20 00:57:20 Gi0/8 LLDP neighbour refreshed
2026-12-20 00:58:25 Gi0/12 LLDP neighbour refreshed

[exit code 0]
````

## Qwen4

> My awk field indices were off. The recorder line format: "2026-12-20 02:15:32 ERROR cam12 segment 02:14 lost: write queue full". Fields: $1=date, $2=time, $3=ERROR, $4=camera, $5=segment, $6=segment time, $7=lost:, $8=reason... Wait, grep ERROR | awk '{print $3}' gave "ERROR" — that's right, $3 is the level. And awk '{print $6}' gave segment time. Let me redo camera counts with $4.
> 
> So: 108 write queue full, 2 no stream (cam11 at 03:32, 03:33 — probably a camera network issue; switch.log might show something, but those are unrelated).
> 
> Let me get the cameras for write queue full and the segment time range. Also check cam11 in switch.log — but that's the unrelated loss. Actually the "unrelated" reason could be something else too, e.g., a camera reboot. Let me check switch.log around 03:30 for cam11 (Gi0/11).



**run_command**

````
{"command": "grep \"write queue full\" recorder.log | awk '{print $4}' | sort | uniq -c; echo ---; grep \"write queue full\" recorder.log | awk '{print $6}' | sort | head -3; grep \"write queue full\" recorder.log | awk '{print $6}' | sort | tail -3; echo ---; grep \"Gi0/11\" switch.log | grep -E \"03:2|03:3\"; echo ---; grep -E \"down|up|err|flap\" switch.log | head -20"}
````

**run_command**

````
{"command": "awk '$3>50 || /util=9[0-9]%/' disk.log | head -40; echo ---; grep -E \"sdb\" disk.log | awk '{split($6,a,\"=\"); if (a[2]+0>20) print}' | head -20"}
````

**Tool result**

````
     20 cam03
     22 cam05
     21 cam08
     22 cam12
     23 cam15
---
02:14
02:14
02:14
02:50
02:51
02:51
---
2026-12-20 03:21:10 Gi0/11 PoE draw 6.1 W
2026-12-20 03:31:35 Gi0/11 link down
2026-12-20 03:33:40 Gi0/11 link up 100 Mb/s
2026-12-20 03:33:45 Gi0/11 device cam11 rebooted after automatic firmware update 4.2.1
2026-12-20 03:33:50 Gi0/11 LLDP neighbour refreshed
---
2026-12-20 01:37:25 Gi0/7 link down
2026-12-20 01:37:30 Gi0/7 link up 100 Mb/s
2026-12-20 03:31:35 Gi0/11 link down
2026-12-20 03:33:40 Gi0/11 link up 100 Mb/s
2026-12-20 03:33:45 Gi0/11 device cam11 rebooted after automatic firmware update 4.2.1

[exit code 0]
````

**Tool result**

````
2026-12-20 00:00:00 sda /data1 util=9% await=6ms throughput=1.6MB/s
2026-12-20 00:00:00 sdb /data2 util=10% await=4ms throughput=1.9MB/s
2026-12-20 00:00:00 sdc /data3 util=9% await=5ms throughput=1.4MB/s
2026-12-20 00:01:00 sda /data1 util=12% await=2ms throughput=1.2MB/s
2026-12-20 00:01:00 sdb /data2 util=12% await=3ms throughput=1.3MB/s
2026-12-20 00:01:00 sdc /data3 util=13% await=5ms throughput=1.7MB/s
2026-12-20 00:02:00 sda /data1 util=15% await=3ms throughput=1.8MB/s
2026-12-20 00:02:00 sdb /data2 util=9% await=6ms throughput=1.6MB/s
2026-12-20 00:02:00 sdc /data3 util=6% await=2ms throughput=1.1MB/s
2026-12-20 00:03:00 sda /data1 util=13% await=2ms throughput=1.0MB/s
2026-12-20 00:03:00 sdb /data2 util=7% await=2ms throughput=1.3MB/s
2026-12-20 00:03:00 sdc /data3 util=11% await=2ms throughput=1.6MB/s
2026-12-20 00:04:00 sda /data1 util=13% await=4ms throughput=1.8MB/s
2026-12-20 00:04:00 sdb /data2 util=11% await=3ms throughput=1.1MB/s
2026-12-20 00:04:00 sdc /data3 util=9% await=4ms throughput=1.4MB/s
2026-12-20 00:05:00 sda /data1 util=13% await=1ms throughput=1.5MB/s
2026-12-20 00:05:00 sdb /data2 util=15% await=4ms throughput=1.7MB/s
2026-12-20 00:05:00 sdc /data3 util=11% await=4ms throughput=1.5MB/s
2026-12-20 00:06:00 sda /data1 util=8% await=2ms throughput=1.5MB/s
2026-12-20 00:06:00 sdb /data2 util=11% await=2ms throughput=1.8MB/s
2026-12-20 00:06:00 sdc /data3 util=9% await=5ms throughput=1.1MB/s
2026-12-20 00:07:00 sda /data1 util=8% await=5ms throughput=1.6MB/s
2026-12-20 00:07:00 sdb /data2 util=10% await=3ms throughput=1.1MB/s
2026-12-20 00:07:00 sdc /data3 util=7% await=1ms throughput=1.6MB/s
2026-12-20 00:08:00 sda /data1 util=12% await=5ms throughput=1.4MB/s
2026-12-20 00:08:00 sdb /data2 util=11% await=1ms throughput=1.5MB/s
2026-12-20 00:08:00 sdc /data3 util=7% await=5ms throughput=1.3MB/s
2026-12-20 00:09:00 sda /data1 util=9% await=3ms throughput=1.1MB/s
2026-12-20 00:09:00 sdb /data2 util=11% await=2ms throughput=1.8MB/s
2026-12-20 00:09:00 sdc /data3 util=12% await=5ms throughput=1.0MB/s
2026-12-20 00:10:00 sda /data1 util=9% await=2ms throughput=1.4MB/s
2026-12-20 00:10:00 sdb /data2 util=13% await=4ms throughput=1.3MB/s
2026-12-20 00:10:00 sdc /data3 util=11% await=5ms throughput=1.7MB/s
2026-12-20 00:11:00 sda /data1 util=10% await=1ms throughput=1.6MB/s
2026-12-20 00:11:00 sdb /data2 util=7% await=3ms throughput=1.8MB/s
2026-12-20 00:11:00 sdc /data3 util=14% await=4ms throughput=1.7MB/s
2026-12-20 00:12:00 sda /data1 util=14% await=6ms throughput=1.1MB/s
2026-12-20 00:12:00 sdb /data2 util=7% await=5ms throughput=1.3MB/s
2026-12-20 00:12:00 sdc /data3 util=7% await=1ms throughput=1.5MB/s
2026-12-20 00:13:00 sda /data1 util=11% await=4ms throughput=1.3MB/s
---
2026-12-20 02:10:00 sdb /data2 util=99% await=1662ms throughput=168.6MB/s
2026-12-20 02:11:00 sdb /data2 util=99% await=1140ms throughput=171.5MB/s
2026-12-20 02:12:00 sdb /data2 util=99% await=2111ms throughput=159.5MB/s
2026-12-20 02:13:00 sdb /data2
````

## Qwen4

> My awk conditions were bad — the first command just printed the whole file (because of the split on $6 maybe... actually the first command was `$3>50 || /util=9[0-9]%/` — hmm, that printed lines with util=9x%? No wait, it printed all lines. Oh — `$3>50`: $3 is "sda"/"sdb"/"sdc" which is non-numeric so >50 is false... hmm, but in awk, "sda" > 50 — string vs number comparison; "sda" is compared as number 0... Actually the issue: $3 is "sda" which converts to 0, so 0>50 is false. Hmm but output shows all lines. Wait, actually the second command was the one with split. Let me re-check: the output shows lines from 00:00 which match neither util=9[0-9]%... wait "util=9%" doesn't match util=9[0-9]%. Hmm, but $3>50... Actually maybe field $3... let me recount: "2026-12-20 00:00:00 sda /data1 util=9% await=6ms throughput=1.6MB/s" → $1=2026-12-20, $2=00:00:00, $3=sda, $4=/data1, $5=util=9%, $6=await=6ms, $7=throughput=1.6MB/s.
> 
> Hmm, `$3>50` — in awk, comparing string "sda" with number 50: since "sda" is not numeric, it's compared as string? No — when one operand is numeric and the other is a "strnum" from command line it's numeric; for fields, fields are strnum if they look numeric. "sda" is not numeric so it's treated as a string, and comparison between string and number... Actually the rule: if one is numeric and other is string, string is compared as number? The rule is: if both numeric → numeric compare; otherwise string compare. "sda" > "50"? As string comparison, "sda" > "50" is true because 's' > '5'. So all lines matched. That explains it.
> 
> Anyway, the key finding: /data2 (sdb) was saturated at 99-100% util from 02:10 through ~02:53, throughput ~150-170 MB/s, await over 1000ms. archive-sync started at 02:10 (per cron.log on 12-19 and 12-20) — the change on 2026-12-18 moved archive-sync from 05:30 to 02:10 with --verify, and motion-index (8 threads since 12-17) also runs at 02:00. Both jobs... motion-index reads from /data1 cache; archive-sync reads /data2. The saturation is on /data2.
> 
> Wait — which job caused it? The culprits could be archive-sync (moved to 02:10). Losses began 02:14 (first segment lost 02:14, saved at 02:15:32). Last segment lost 02:51 (saved at ~02:52+). archive-sync ended 02:53:34. That matches perfectly: archive-sync runs 02:10–02:53, saturating /data2, and segments lost 02:14–02:51.
> 
> But also motion-index runs 02:00–02:35. Losses started at 02:14, not 02:00 — motion-index alone (even with 8 threads) doesn't saturate (nights 12-16, 12-17, 12-18 had motion-index at 02:00 with 0-88 losses; well 12-19 had 88 losses... hmm, 12-19 had 88 lost. Interesting. On 12-19, both motion-index and archive-sync overlapped (archive-sync started 02:10 on 12-19 too). But recorder.log only covers 12-20 00:00–07:00. The daily summary says 12-19 lost 88. Hmm — but the question is about the night of 2026-12-20.
> 
> Wait, actually is the "night of 2026-12-20" the 12-20 log (00:00-07:00)? Yes, recorder.log covers 2026-12-20 from 00:00 to 07:00, and daily_summary.csv "night 2026-12-20" has 110 lost. So the 110 losses in recorder.log on 12-20: 108 write queue full + 2 no stream (cam11 reboot after firmware update).
> 
> Hmm, but wait: 12-19 also had 88 lost — maybe that was also archive-sync related but partial? Not needed for the report. Actually, hold on — the change was made 2026-12-18 at 16:42. On 12-19, archive-sync ran 02:10–02:53:44. 88 lost. On 12-20, 108 lost + 2 unrelated = 110. The main incident on the night of 2026-12-20.
> 
> Hmm, but is the culprit archive-sync or motion-index? Let's think: the change log says archive-sync was moved from 05:30 to 02:10 and given --verify. The saturation on /data2 started exactly at 02:10 (throughput jumped to 168 MB/s — that's the archive sync reading/writing). motion-index reads /data1 cache. But wait — does motion-index write to /data2? The crontab change note says "8 threads instead of 4 (faster indexing, CPU only, reads from /data1 cache)". The archive-sync command reads /data2 and writes to nas:/archive. So archive-sync is reading /data2 at high rate, saturating it.
> 
> But hmm — the losses started at 02:14, and archive-sync started at 02:10. What about motion-index at 02:00? Did /data2 saturate at 02:00? Let me check disk.log at 02:00-02:10. From the grep output, the first saturated line was 02:10. So archive-sync caused it. Also the throughput 168 MB/s on sdb.
> 
> Actually wait, could motion-index be the culprit via its 8 threads? Its 02:00 start on 12-19/12-20 didn't cause saturation until archive-sync joined at 02:10. And on 12-16/17/18, archive-sync ran at 05:30 with no losses. So the culprit job is archive-sync, and the change date is 2026-12-18.
> 
> Let me verify: does /data1 or /data3 show saturation anywhere? And check WARN "slow write" — those were cam15 (data2). Also check whether the sdb saturation window matches 02:10–02:53.
> 
> Also need to double check the exact first/last lost segment times: first lost segment 02:14, last lost segment 02:51. Let me confirm by looking at sorted unique segment times.
> 
> Also confirm the 2 "no stream" losses are cam11 (different reason: camera reboot/firmware update) — those are the unrelated ones.
> 
> Let me also check disk.log around 02:00-02:10 and after 02:53 to see the saturation window, and check /data1 and /data3 for any anomalies (maybe unrelated losses? No — the unrelated ones are the 2 no-stream).
> 
> Also, I should double check whether any WARN segments were lost later (retry) — README says WARN = saved. So lost = ERROR only. 108 + 2 = 110 matches daily_summary.
> 
> Let me verify more details.



**run_command**

````
{"command": "grep \"sdb\" disk.log | awk '$2>=\"02:05:00\" && $2<=\"02:12:00\"'; echo ---; grep \"sdb\" disk.log | awk '$2>=\"02:52:00\" && $2<=\"02:56:00\"'; echo ---; grep \"sdb\" disk.log | awk 'NR%5==1' | head -0; echo \"max await sdb:\"; grep sdb disk.log | sed 's/.*await=\\([0-9]*\\)ms.*/\\1/' | sort -n | tail -1; echo \"sda/sdc anomalies:\"; grep -E \"sda|sdc\" disk.log | sed 's/.*await=\\([0-9]*\\)ms.*/\\1/' | sort -n | tail -3"}
````

**run_command**

````
{"command": "grep \"write queue full\" recorder.log | awk '{print $6}' | sort -u | head -1; grep \"write queue full\" recorder.log | awk '{print $6}' | sort -u | tail -1; echo ---; grep -c \"cam11\" recorder.log; grep \"cam11\" recorder.log | awk '$6>=\"03:30\" && $6<=\"03:36\"'; echo ---; grep WARN recorder.log | awk '{print $4}' | sort | uniq -c; echo ---; grep WARN recorder.log | awk '{print $6}' | sort -u | head -2; grep WARN recorder.log | awk '{print $6}' | sort -u | tail -2"}
````

**Tool result**

````
2026-12-20 02:05:00 sdb /data2 util=8% await=2ms throughput=1.9MB/s
2026-12-20 02:06:00 sdb /data2 util=7% await=4ms throughput=1.5MB/s
2026-12-20 02:07:00 sdb /data2 util=12% await=2ms throughput=1.2MB/s
2026-12-20 02:08:00 sdb /data2 util=10% await=4ms throughput=1.6MB/s
2026-12-20 02:09:00 sdb /data2 util=7% await=4ms throughput=1.9MB/s
2026-12-20 02:10:00 sdb /data2 util=99% await=1662ms throughput=168.6MB/s
2026-12-20 02:11:00 sdb /data2 util=99% await=1140ms throughput=171.5MB/s
2026-12-20 02:12:00 sdb /data2 util=99% await=2111ms throughput=159.5MB/s
---
2026-12-20 02:52:00 sdb /data2 util=99% await=1056ms throughput=172.2MB/s
2026-12-20 02:53:00 sdb /data2 util=99% await=1220ms throughput=152.6MB/s
2026-12-20 02:54:00 sdb /data2 util=8% await=6ms throughput=1.2MB/s
2026-12-20 02:55:00 sdb /data2 util=11% await=5ms throughput=1.7MB/s
2026-12-20 02:56:00 sdb /data2 util=12% await=4ms throughput=1.8MB/s
---
max await sdb:
2532
sda/sdc anomalies:
6
6
6

[exit code 0]
````

**Tool result**

````
02:14
02:51
---
420
2026-12-20 03:31:07 INFO  cam11 segment 03:30 saved 13.8 MB in 0.15 s
2026-12-20 03:32:03 INFO  cam11 segment 03:31 saved 13.0 MB in 0.22 s
2026-12-20 03:33:05 ERROR cam11 segment 03:32 lost: no stream
2026-12-20 03:34:08 ERROR cam11 segment 03:33 lost: no stream
2026-12-20 03:35:07 INFO  cam11 segment 03:34 saved 12.8 MB in 0.45 s
2026-12-20 03:36:07 INFO  cam11 segment 03:35 saved 12.7 MB in 0.34 s
2026-12-20 03:37:03 INFO  cam11 segment 03:36 saved 13.5 MB in 0.45 s
---
     22 cam03
     20 cam05
      1 cam07
     21 cam08
     20 cam12
     19 cam15
---
01:37
02:11
02:51
02:52

[exit code 0]
````

## Qwen4

> Everything is consistent:
> 
> Main incident:
> - Volume: /data2 (sdb), saturated 02:10–02:53 (util 98–100%, await 1000–2532 ms, throughput ~150–175 MB/s) exactly while archive-sync ran (02:10:00–02:53:34 per cron.log).
> - Affected cameras: cam03, cam05, cam08, cam12, cam15 — all on /data2.
> - 108 segments lost ("write queue full"), first lost segment 02:14, last lost segment 02:51.
> - Cause: archive-sync was rescheduled from 05:30 to 02:10 on 2026-12-18 (change by marco), overlapping motion-index and saturating /data2.
> - Culprit job: archive-sync. Change date: 2026-12-18.
> 
> Unrelated: 2 segments (cam11 at 03:32, 03:33) lost due to camera reboot after automatic firmware update (switch.log Gi0/11 link down 03:31:35, up 03:33:40).
> 
> WARN slow writes: cam03, cam05, cam07, cam08, cam12, cam15 — mostly /data2 cameras during 02:11–02:52 (saved, but slow). cam07 at 01:37 — hmm, one WARN for cam07 at 01:37? That's probably related to the Gi0/7 link down at 01:37:25. Let me check that WARN line. Actually cam07 WARN at 01:37 — likely a slow write or network retransmit. Not a loss, so it doesn't count. Let me check it anyway.
> 
> Let me double-check the cam07 WARN line and confirm no other losses. Also verify total: 6720 lines in recorder.log = 16 cams × 420 min. Errors = 110. 108 + 2 = 110. ✓ matches daily_summary.
> 
> One more sanity check: the motion-index job with 8 threads — could that be the culprit instead? Evidence: saturation started exactly at 02:10 when archive-sync started (motion-index started 02:00, no saturation 02:00–02:09). The throughput of 150–175 MB/s on sdb is consistent with archive-sync reading /data2. Also note the previous change (12-17, motion-index 8 threads) didn't cause losses on 12-17/12-18 (daily summary: 0 losses those nights). On 12-19 there were 88 losses — that was the first night with archive-sync at 02:10 (change made 12-18 16:42, so it took effect 12-19). Hmm wait, but then 12-19 also had losses from the same cause. That's fine — the question asks about the night of 2026-12-20. The change date is 2026-12-18.
> 
> Hmm, but wait — is it possible that the main incident is actually on 12-19 and... no, recorder.log covers only 12-20. The night of 2026-12-20 = the log we have. 110 lost that night: 108 main + 2 unrelated.
> 
> Also check the cam07 WARN at 01:37 and whether Gi0/7 link flap caused anything. Let me look.
> 
> Recommendation: Move archive-sync back out of the recording window / restore it to a time when cameras aren't recording (e.g., 05:30), or rate-limit it (ionice -c3 / throttle throughput) so it doesn't saturate /data2. The original cron had "ionice -c3" — the change removed ionice! Original: "30 5 * * * ionice -c3 archive-sync /data2 nas:/archive" → new: "10 2 * * * archive-sync --verify /data2 nas:/archive". So the new job lost ionice and moved to 02:10. Recommendation: restore ionice (idle priority) and/or reschedule archive-sync outside the recording window, or throttle its I/O so /data2 stays responsive.
> 
> Let me check the cam07 WARN line and confirm the numbers once more, then write report.json.

All the evidence lines up. Let me check the remaining details (the cam07 WARN, and a final count verification) before writing the report.

**run_command**

````
{"command": "grep WARN recorder.log | grep cam07; echo ---; grep \"Gi0/7\" switch.log | grep -E \"01:3\"; echo ---; echo \"total lines:\"; grep -c \"\" recorder.log; echo \"ERROR lines:\"; grep -c ERROR recorder.log; echo \"saved INFO:\"; grep -c \"INFO\" recorder.log; echo \"cameras on /data2:\"; grep \",/data2$\" cameras.csv"}
````

**Tool result**

````
2026-12-20 01:38:09 WARN  cam07 segment 01:37 saved 15.4 MB in 0.35 s, stream stalled for 3.2 s
---
2026-12-20 01:35:15 Gi0/7 PoE draw 7.4 W
2026-12-20 01:37:25 Gi0/7 link down
2026-12-20 01:37:30 Gi0/7 link up 100 Mb/s
---
total lines:
6720
ERROR lines:
110
saved INFO:
6507
cameras on /data2:
cam03,loading dock 2,Gi0/3,/data2
cam05,loading dock 1,Gi0/5,/data2
cam08,entrance 3,Gi0/8,/data2
cam12,entrance 3,Gi0/12,/data2
cam15,counter 1,Gi0/15,/data2

[exit code 0]
````

## Qwen4

> Everything verified:
> - 6720 total lines = 6507 saved + 110 lost (108 write queue full + 2 no stream). ✓ matches daily_summary (110).
> - Main incident: /data2, 02:10–02:53 saturation matching archive-sync run (02:10:00 START, 02:53:34 END on 12-20). Lost segments 02:14–02:51 on cam03, cam05, cam08, cam12, cam15 — exactly the five /data2 cameras.
> - Cause: archive-sync moved from 05:30 to 02:10 on 2026-12-18 by marco (change log), which removed ionice and overlapped the recording/night window, saturating /data2 (99-100% util, await >1s, 150-175 MB/s).
> - Culprit job: archive-sync. Change date: 2026-12-18.
> - Unrelated: 2 segments (cam11, 03:32 & 03:33) lost due to "no stream" — camera rebooted after automatic firmware update (switch.log Gi0/11 link down 03:31:35, up 03:33:40, "rebooted after automatic firmware update").
> 
> Note: cam07 WARN at 01:37 was a brief switch link flap (5 seconds) — segment saved, no loss. Not relevant.
> 
> Now write report.json.

All numbers verified. Writing the report:

**write_file**

````
{"path": "report.json", "content": "{\n  \"affected_cameras\": [\"cam03\", \"cam05\", \"cam08\", \"cam12\", \"cam15\"],\n  \"lost_segments\": 108,\n  \"first_lost\": \"02:14\",\n  \"last_lost\": \"02:51\",\n  \"volume\": \"/data2\",\n  \"culprit_job\": \"archive-sync\",\n  \"change_date\": \"2026-12-18\",\n  \"unrelated_lost_segments\": 2,\n  \"recommendation\": \"Move archive-sync back out of the recording window (or keep it idle-I/O throttled with ionice -c3 as before) so it never overlaps camera recording and saturates /data2.\"\n}\n"}
````

**Tool result**

````
wrote 455 bytes to report.json

````

## Qwen4



**run_command**

````
{"command": "python3 -m json.tool report.json"}
````

**Tool result**

````
{
    "affected_cameras": [
        "cam03",
        "cam05",
        "cam08",
        "cam12",
        "cam15"
    ],
    "lost_segments": 108,
    "first_lost": "02:14",
    "last_lost": "02:51",
    "volume": "/data2",
    "culprit_job": "archive-sync",
    "change_date": "2026-12-18",
    "unrelated_lost_segments": 2,
    "recommendation": "Move archive-sync back out of the recording window (or keep it idle-I/O throttled with ionice -c3 as before) so it never overlaps camera recording and saturates /data2."
}

[exit code 0]
````

## Qwen4

> Done. Summarise.

## Incident summary

**Main incident — `/data2` saturation (108 segments lost):** On the night of 2026-12-20, the `archive-sync` job ran from 02:10 to 02:53 and drove `/data2` (sdb) to 98–100% utilisation with ~150–175 MB/s throughput and write waits of 1–2.5 seconds. The recorder's write queue filled and 108 segments were lost with "write queue full" between segment starts 02:14 and 02:51, affecting exactly the five cameras stored on `/data2`: cam03, cam05, cam08, cam12, cam15. The root cause was the crontab change on **2026-12-18**, when marco moved `archive-sync` from `30 5 * * *` to `10 2 * * *` and added `--verify` — placing the heavy I/O job right in the middle of the recording night (and dropping the original `ionice -c3` idle priority). Note the same job change also explains the 88 losses on 12-19, its first night in effect.

**Unrelated losses (2 segments):** cam11 lost segments 03:32 and 03:33 ("no stream") because the camera rebooted after an automatic firmware update — the switch log shows Gi0/11 link down at 03:31:35 and up at 03:33:40. This has a different cause and was counted separately.

**Verification:** recorder.log contains 6720 lines (6507 saved + 110 ERROR), matching daily_summary.csv's 110 lost for 2026-12-20; the 108 queue-full losses break down as cam03×20, cam05×22, cam08×21, cam12×22, cam15×23, all within the archive-sync window, while `disk.log` shows `/data1` and `/data3` never exceeded 6 ms await all night.

**Recommendation (in report.json):** reschedule `archive-sync` outside the recording window and/or restore the `ionice -c3` idle-I/O throttling so it can never starve camera writes.

