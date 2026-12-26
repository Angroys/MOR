# Dates and calendars: 9 Python libraries in Blood

Ports for calendars, schedules and sun times. Each one covers part of the original, and its repository lists the limits.

[All libraries](../README.md) · [How it was measured](../README.md#how-the-ports-were-measured)

| Library | For | Task measured | Python (ms) | Blood (ms) | All tasks |
| --- | --- | --- | ---: | ---: | --- |
| [astral-blood](../../../../../astral-blood) | Sunrise, sunset, twilight and the position of the sun | Sun times of 60 days | 3.68 | 1.43 | 1.7 to 2.6 times faster |
| [convertdate-blood](../../../../../convertdate-blood) | Dates in the Hebrew, Islamic, Julian, Indian, Coptic and other calendars | 200 dates to the Islamic calendar | 0.432 | 0.502 | from 1.8 times slower to 29 times faster |
| [croniter-port-blood](../../../../../croniter-port-blood) | The next and previous times of a cron expression | 200 times of a weekday schedule | 4.46 | 0.782 | 5.7 to 18 times faster |
| [cronsim-blood](../../../../../cronsim-blood) | Times of a cron expression, the way Debian's cron finds them | 200 times of a weekday schedule | 3.92 | 0.669 | 4.2 to 36 times faster |
| [iso8601-blood](../../../../../iso8601-blood) | Read ISO 8601 dates and times | Read 500 times in UTC | 3.18 | 1.51 | 1.3 to 2.1 times faster |
| [jdatetime-blood](../../../../../jdatetime-blood) | Jalali (Persian) calendar dates | 500 dates from Gregorian | 3.02 | 1.34 | 1.1 to 2.9 times faster |
| [jdcal-blood](../../../../../jdcal-blood) | Julian dates, as astronomers use them | 1,000 dates to Julian dates, one call each | 1.39 | 1.43 | from about the same to 4.8 times faster |
| [pytimeparse-blood](../../../../../pytimeparse-blood) | Seconds from text such as "1h 32m" | 210 durations | 1.29 | 0.391 | 1.2 to 3.3 times faster |
| [timeago-blood](../../../../../timeago-blood) | Say how long ago something was, such as "3 minutes ago" | 500 times in English | 1.08 | 1.1 | from about the same to 2.4 times faster |

"Compiled" means that the original already uses compiled code.
