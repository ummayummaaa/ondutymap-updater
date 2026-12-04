# OnDutyMap updater

Public execution kit for https://ondutymap.ioanniskotidism.workers.dev.

`updater.mjs` is the standalone Node 22+ updater bundled from OnDutyMap: it fetches official Greek Ministry of Health PDFs, parses them strictly, imports via authenticated API, then verifies saved rows and PDF SHA-256. It contains no credentials.

`cloud-check.py` independently extracts the original PDFs with pdfplumber and submits a comparison against saved records. Disagreements fail the job and do not rewrite records. Public results: `/api/cloud-audit-status`.

The existing scheduled job independently checks indexed PDFs for yesterday through 14 days ahead in Europe/Athens when the public Worker advertises `hospitalAuditHorizon` in `/api/config`. Older Workers continue to receive the protected three-date audit. The collector independently compares each farther publication with the stored rows and verifies the archived original’s SHA-256 before extending the manifest. The uploader retains the published revisions in the existing Cloudflare archive under their SHA-256 hashes. The new Worker also records the official URL, publication label, revision and time of download. The newest listed revision is always the one checked for public schedules. The manifest keeps the legacy near-date fields for the Sites transport. The optional `horizon` contains per-date independent verification timestamps and explicit blocked references. An unavailable official index preserves the prior evidence and its timestamp.

GitHub Actions runs on standard Ubuntu every three hours and supports manual dispatch. UPDATER_TOKEN is stored only as an encrypted Actions secret. No caches or artifact uploads are used. Telegram notifications are not configured on this Cloudflare copy.

For manual execution, provide the updater credential through stdin JSON only. Never commit or print credentials. The Worker accepts only the hash of this credential. PDFs and hospital schedule data remain on Cloudflare D1.

### Automatic recovery (16 November 2026)

The existing workflow runs every twenty minutes and retries the original updater at most three times. It keeps a failing status when any published source cannot be processed. A fresh source manifest may still contain independently matched required dates, with the unresolved future original explicitly in `blockedDays`; this is not an all-days approval. Both Sites transports preserve the blocked date instead of treating it as unpublished. Expiry and exact comparison remain strict.

User decision on 16 November 2026 supersedes the earlier block: omit only the isolated `2` on page 4, `Μαιευτική`, first time column 08:00–14:30, in the 17 November original with SHA-256 `b1f3a687c6e1fcdd8f20de539ac95ca7d73c7ee4b209ad26637582954f75aac9`. This is an explicitly accepted source omission, not an official correction or an inferred hospital. Both independently implemented parsers bind the exception to the exact original hash and cell; any changed source or other numeric cell still fails. The original PDF remains unchanged. Main parsed data record `sourceExceptions`. All 109 remaining intervals must match independent extraction; usual freshness, completeness, identity, time and restriction checks remain in force.

If the mutable raw GitHub URL serves expired metadata, readers fall back to the same repository's public Contents API. Both paths retain the original timestamp and strict expiry; Python pins one manifest per independent run. The restricted-network test accepts an explicitly blocked future source only while both required dates are independently extracted with zero direct Ministry requests; it does not turn the overall audit green.

### Hospital websites

The existing updater job reads the public hospital sources for yesterday through 14 days ahead in Europe/Athens. This step runs before the Ministry import and uses the same workflow schedule. It publishes its own `hospital-reports.json` on the `source-mirror` branch with the existing Actions repository token. Successful checks and technical failures can appear in the same file. Each observation keeps its original time and source URL. The publisher rejects timestamps older than 30 minutes, future timestamps outside clock tolerance, unknown source origins, and conflicting dates or shift boundaries.

Run the collector and validator from this folder to check without writing to GitHub.

```sh
node hospital-reports.mjs --horizon
node --test tests/hospital-reports-manifest.test.mjs
```

Rebuild the standalone collector from the adjacent `attica-duty` project after changing official source adapters.

```sh
./node_modules/.bin/esbuild scripts/check-hospital-reports.mjs --bundle --platform=node --format=esm --target=node22 --outfile=../ondutymap-recovery-20261116/hospital-reports.mjs
```

The same scheduled workflow independently checks hospital publications for the Athens date horizon. It publishes recent, source-attributed observations to `hospital-reports.json` on the existing `source-mirror` branch. This step runs before the Ministry fetch, including when that site is unreachable. Observations expire after 30 minutes and do not establish Ministry schedule status.
