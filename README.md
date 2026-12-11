# Public roster movement evidence

Reads the public Elite Prospects team transaction RSS channels for the fourteen
Swiss National League clubs. `latest.json` contains only public movement facts,
original EP links, acquisition times and source errors. It is not a full roster.

The private Fantahockey application and fantasy lineups, locks, points, accounts,
credentials and databases are never copied here. This worker has no access to the
website or its private application repository. It publishes only `latest.json`
using an ephemeral token scoped to this public repository.

The website downloads the file over HTTPS and retains the original acquisition
times; failed or stale sources cannot become fresh evidence. Rumours, future
moves and uncorroborated identities do not authorize roster changes.

Source: https://www.eliteprospects.com/rss-feeds

Collection is scheduled at minutes 7, 22, 37 and 52 each hour to tolerate delayed GitHub scheduling. The receiving site retries independently every 15 minutes; source timestamps and expiry remain strict. Schedules are best effort and never make failed acquisitions fresh.

<!-- fh-ep-watchdog: 2026-12-11T12:30:02+00:00 -->
