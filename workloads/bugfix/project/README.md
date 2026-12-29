# tinyq

A small job queue on SQLite. This file is the specification; the code should follow it.

**Backoff.** `delay(attempt)` is the wait in seconds before a retry. The first retry is attempt 1 and waits `base`
seconds. Each later retry waits `factor` times longer, never more than `cap`.

**Cron.** Five fields: minute, hour, day of month, month, day of week. Lists (`1,15`), ranges (`9-17`, both ends
included) and steps (`*/15`, `10-40/10`) work in every field. In day of week, 0 and 7 are both Sunday and 1 is Monday.
As in standard cron, when day of month *and* day of week are both restricted, the job runs when *either* matches.
`next_after(t)` returns the first matching minute strictly after `t`.

**Store.** `claim()` hands out the most urgent job that is due: highest `priority` first, then earliest `run_at`, then
lowest id. A claimed job is leased; if the worker disappears and the lease runs out, the job becomes ready again.
A job whose lease is still valid must never be handed out twice.

**Worker.** A failing job is retried with backoff until it has been tried `max_attempts` times in total. After that it
is `dead`. A job without a handler is `dead` immediately.

Run the tests with `python3 -m unittest`.
