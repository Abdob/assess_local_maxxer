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
