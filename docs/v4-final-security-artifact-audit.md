# REMNANT V4 / PRISM-Cache — Internal Security and Artifact Audit

**Audit date:** 7 December 2026  
**Audited revision:** merge commit `984d11081438f0b182f1047046e62b100ce60584`  
**Review type:** Internal source/documentation review. Not an independent security assessment or certification.

## Executive status

The reviewed V4 evidence path is deliberately body-free: the event journal uses an allowlisted metadata schema, the recipient oracle computes a response-body digest without retaining the raw body in its decision object, and SQLite persists event metadata and recipient-decision fields rather than response bodies or canary values. The importer and documentation retain an important trust boundary: the proxy-matrix importer is a controlled research-artifact importer, not a universal sanitizer for arbitrary untrusted JSON.

Filesystem and error-output issues were identified and addressed on the audit branch: SQLite database paths now expand `~` consistently, reject database-path symbolic links and use POSIX mode `0600`; CLI exports reject symbolic links and use POSIX mode `0600`; malformed YAML errors no longer echo parser source excerpts. Regression tests were added. The complete V4 workflow, including the new regression tests and dependency audit, passed on commit `099f850e57f1f70f6d60eb34ca67d7a449ef8a8b` (run `47875174985`). A documentation-only update followed; the latest documentation head is undergoing a repeat CI run.

## Confirmed controls in reviewed code

### Event metadata
- `EventJournal` accepts only a fixed allowlist of metadata keys.
- Sensitive-looking keys (authorization, cookie, token, secret, password, credential, API key, canary, body) are rejected.
- Metadata values must be scalar and string values must match the synthetic-label grammar.
- Event sequence assignment and snapshots are protected by a thread lock.
- The allowlist is an application-level schema control; it does not replace review of every call site or protect against malicious changes to the source itself.

### Recipient oracle
- Raw response bytes are consumed to compute SHA-256 and parse the controlled JSON representation.
- The returned decision contains classification, principal labels, boolean canary/header match flags, and a body digest—not the raw body or canary value.
- Foreign canary and principal-specific-header matches are treated as UNSAFE.
- Missing/ambiguous evidence is INCONCLUSIVE.
- A digest is a correlation/consistency value and can still reveal equality across records; it is not encryption or anonymization.

### SQLite evidence
- The V4 store writes event and decision records transactionally and rolls back failed writes.
- Stored event metadata and decision fields do not include raw response bodies or canary values.
- Separate event and decision hash chains are verified against stored row ordering and chain heads.
- Hash chains are not externally signed, anchored, or immutable against an attacker able to rewrite the database and recompute the chains.
- Run metadata such as status, timestamps, and configuration digest is not independently anchored by an external signature.

### Import/export boundary
- The documented proxy-matrix importer normalizes selected fields and hashes canary values rather than exporting their raw values.
- The importer is not a general-purpose sanitizer for arbitrary JSON. Treat only the documented controlled experiment artifact format as trusted input; inspect artifacts before redistribution.
- The V4 SQLite export is documented as body-free. This does not imply that every unrelated legacy V1/V2/V3 export format has identical guarantees.

## Findings

### SEC-01 — SQLite evidence file permissions were not enforced
- **Severity:** Medium (local confidentiality / multi-user host)
- **Evidence:** The merged constructor created parent directories and opened the SQLite file without setting a restrictive file mode. The resulting mode depended on the host's umask.
- **Impact:** On a shared host with a permissive umask, experiment metadata and decisions could be readable by other local users.
- **Fix on audit branch:** Expand the database path consistently, reject a symbolic-link database path, and apply POSIX mode `0600` after opening. Added tests cover home-path expansion, POSIX mode, and symbolic-link rejection.
- **Status:** Fix and regression tests passed in V4 workflow run `47875174985` on commit `099f850e57f1f70f6d60eb34ca67d7a449ef8a8b`. Parent-directory permissions remain the operator's responsibility.

### SEC-02 — Dependency versions were not fully constrained in the merged V4 source
- **Severity:** Medium (supply-chain and reproducibility)
- **Evidence:** The merged source did not include a tested dependency snapshot.
- **Impact:** A clean installation could resolve a different dependency set later, weakening reproducibility.
- **Fix on audit branch:** Added `constraints-v4.txt` from the recorded maintainer-operated Ubuntu 24.04 / Python 3.12.3 environment and wired it into V4 CI and the independent-operator guide.
- **Validation:** `pip-audit -r constraints-v4.txt` passed in V4 workflow run `47875174985`; its log states **No known vulnerabilities found**.
- **Status:** Remediated for the recorded environment. Re-run the scan whenever dependencies change; this point-in-time result is not a future guarantee.


### SEC-03 — Malformed YAML parser errors could echo source excerpts
- **Severity:** Medium (accidental disclosure through CLI error output)
- **Evidence:** The merged configuration loader embedded the complete PyYAML exception text in `ConfigFormatError`. PyYAML parser diagnostics can include a source-line excerpt; malformed configuration containing a sensitive scalar could therefore expose that scalar in a traceback.
- **Fix on audit branch:** Error messages now report only the parser line/column and suppress the chained PyYAML exception. The CLI also catches expected input/filesystem/database errors and prints a concise message without a traceback. Regression tests supply a secret marker in malformed YAML and assert it is absent from both the exception and CLI output.
- **Status:** Code and regression test passed in V4 workflow run `47875174985`.

### SEC-04 — CLI evidence exports inherited ambient file permissions
- **Severity:** Medium (local confidentiality / multi-user host)
- **Evidence:** The merged CLI wrote JSON evidence exports using `Path.write_text` without enforcing restrictive permissions; the file mode depended on the process umask.
- **Fix on audit branch:** Export paths that are symbolic links are rejected; on POSIX, exported evidence files are changed to mode `0600`. A regression test checks the mode and confirms a symlink target is not overwritten.
- **Status:** Code and regression test passed in V4 workflow run `47875174985`.

## Sensitive-data handling conclusions

| Surface | Finding | Boundary |
|---|---|---|
| Event journal | Allowlisted scalar metadata; sensitive keys rejected | Must continue to review every metadata call site |
| Oracle decision | Raw body/canary not returned; digest and boolean match flags retained | Body digest can correlate equal content |
| SQLite | Body-free event/decision schema; separate hash chains | Same-database hashes are not external authenticity |
| Proxy-matrix import | Selected-field normalization and canary hashing are documented | Not a sanitizer for arbitrary untrusted JSON |
| CLI output | Demo emits labels, statuses, classifications and evidence integrity state | Caller-supplied output/database paths remain filesystem operations |
| Temporary files | No complete OS-level temporary-file/permission audit has been established in this pass | Requires a dedicated review of all scripts and runtime paths |

## Temporary-file and build-workspace review

The V4 source and `scripts/v4/` helpers were checked for temporary-file primitives and cleanup behavior.

- The real-proxy matrix uses Python's `tempfile.TemporaryDirectory` for generated Skipper/Trickster configuration files. On POSIX, the standard-library temporary directory is created with owner-only access (mode `0700`) and is removed on context exit.
- The generated proxy configuration contains fixed loopback endpoints and test routing only; no production credentials or user data are written there.
- The Skipper build helper uses a dedicated path under GitHub Actions' `RUNNER_TEMP` (or `/tmp` for local execution), removes only that named workspace, clones a pinned upstream tag, and records source/binary hashes. It does not place credentials in the workspace.
- The matrix's persistent JSON output is a sanitized, intentionally published experiment artifact rather than a temporary file; it contains response digests/metadata, not raw response bodies or raw canary values.
- No additional `tempfile`, `mktemp`, or `NamedTemporaryFile` use was found in the reviewed V4 scripts.

**Conclusion:** No additional temporary-file permission or cleanup defect was confirmed in this bounded review. This does not replace a review of every possible caller-supplied output path or the host's filesystem/mount permissions.

## Hash-chain limitations that must remain visible

1. The event and decision chains detect accidental or partial modification when the stored chain head and database are trusted.
2. An actor with write access to the database can alter records and recompute the hashes and chain heads.
3. The chains are not signed with a key held outside the database.
4. There is no external timestamping or immutable storage anchor.
5. Hash-chain verification does not prove the truth of the original observations; it proves consistency of the stored records under the implemented hash model.

## Security release recommendation

Do not describe REMNANT as independently security-certified, production-hardened, or a universal artifact sanitizer. Keep the importer trust boundary, hash-chain limitations, five-trial real-proxy scope, and synthetic-vs-real distinction prominent. Merge the audit-branch SQLite permission/path fix only after its tests pass. The bounded temporary-file review found no additional defect. Dependency constraints and a point-in-time vulnerability scan are now in place, but must be maintained.

## Audit boundary

This report reflects direct inspection of the event journal, authentication-state controller, recipient oracle, SQLite evidence store, importer entry point, package metadata, and security/evaluation documentation. It is not a full penetration test, continuous dependency CVE monitoring, formal threat model validation, or independent security review. External security review remains outstanding.
