# Security policy

## Reporting a vulnerability

Do not open a public issue. Use **Security → Report a vulnerability** on the GitHub
repository (private vulnerability reporting). Include the version, steps to reproduce and
impact. This is a volunteer project, so no response time is guaranteed.

## Supported versions

Only the latest 0.x release receives fixes.

## What v0.1.0 protects, and what it does not

OpenOrigin detects that files differ from what was recorded in **your** database.

- **No authentication.** Records and exports are unsigned. Anyone who can write the
  database can rewrite history, including digests. The digest cross-check catches
  accidental corruption and careless edits only.
- **No truth or completeness.** Recorded claims are whatever the user entered.
- **Point in time.** Files can change after `verify` and before you load them.
- **Coverage gaps.** `.git`, `.openorigin` and the database in use are skipped. External
  symlinks, special files and unreadable items are not hashed. Empty directories,
  permissions, ownership and timestamps are not recorded.
- **Not a malware scanner.** Unsafe formats such as pickle stay unsafe when verified.
- **Local data is sensitive.** The database holds absolute paths, file names and metadata.
  Exports omit locations but include file names, link targets (absolute ones redacted)
  and all metadata. Review before sharing.

## Handling of untrusted input

The scanner does not follow symlinks inside a scanned directory or open special files, SQL is parameterized,
and terminal output escapes control characters. It never executes or deserializes
artifact contents.
