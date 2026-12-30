[Home](../README.md) · [简体中文](runtime.zh-CN.md)

# How collection runs

Tollarch verifies local declarations and reads local snapshots. Operators run collectors separately. Enabling an entry never starts a process. Automatic reads run at startup and every five minutes. Opening the page can still read the file after automatic reads stop. To stop completely, stop collection, revoke its data access and disconnect the report. [Withdraw model access separately](upgrade-and-withdrawal.md).

Publish from one host on a local filesystem with directory locks and atomic replacement. Local jobs can run concurrently. A source cannot switch entries, resources, allowance references or linked entitlements. Older observations and different results at the same instant fail. Use a new source for changes. Collectors must never receive signing keys, gateway administrator credentials or browser sessions. They cannot distribute personal accounts, spend resets or invoke models through reports.

## Optional offline Kiro job

The Linux systemd units `deploy/systemd/tollarch-kiro-report.service` and `deploy/systemd/tollarch-kiro-report.timer` run without network access. A separate sync must atomically replace `/var/lib/tollarch-input/kiro-cli.csv` with the authorized complete CLI export for one UTC day. The [daily export](https://kiro.dev/docs/enterprise/monitor-and-track/user-activity/csv/) is scheduled for 02:00 UTC. The timer runs at 02:30 UTC with up to three minutes of jitter.

1. Put reviewed `tools/export.py` read-only in `/opt/tollarch-collectors/`. Create user `tollarch-collector` and group `tollarch-reports`. Allow that user to read the CSV. Keep the raw file away from the gateway.
2. Create `/var/lib/tollarch-reports` owned by that user and group with mode `0750`. Add the gateway user to the group. Mount it read-only at `$TOLLARCH_EXTENSION_DIR/reports`. The service uses `--group-readable` for mode `0640`. Separate collectors with different trust levels and verify sources and targets before publishing.
3. Place both units in `/etc/systemd/system`. Check paths, permissions and the first CSV.

```sh
systemd-analyze verify /etc/systemd/system/tollarch-kiro-report.{service,timer}
systemctl daemon-reload
systemctl start tollarch-kiro-report.service
systemctl status tollarch-kiro-report.service
systemctl enable --now tollarch-kiro-report.timer
```

4. Install Kiro. Connect `daily-cli` without accounts. Check the previous day’s CLI credits and overage against the [report rules](reports.md). If sync runs late, start the service again. The original expiry still applies.
5. Run `systemctl disable --now tollarch-kiro-report.timer` and stop `tollarch-kiro-report.service` if active. Another scheduler may run the same one-shot command with the same permissions.

## Local experiment

```sh
python3 -I -B tools/lab_bridge.py
```

Two temporary loopback listeners accept fixed synthetic data only. No credentials, custom messages, external targets or production gateway traffic are involved. Readiness returns 200. Streaming and tools each return 400 with zero mock calls. A compatible request returns 200 after one call. Exhaustion returns 429 after two cumulative calls. Both listeners close automatically.

## Proposal only — a separate protocol adapter

Current packages carry data only. This design has no installation path in the current schema.

- Prefer an approved official preset or a fixed compatible endpoint. Consider translation only under explicit terms. Client tasks, agent sessions and inference differ in tools, context and billing. Keep report-only sources read-only. Require documented authorization for the application. Never import browser sessions, share personal logins or relay around restrictions.
- List kind, protocols, regions, origin, version, digest, permissions and terms revision. Review capabilities separately. Pause new calls and review changes to origin, permissions, egress or billing. Allow no Docker socket or arbitrary commands in the package directory.
- Verify signatures and image digests. Run outside Tollarch with a nonprivileged identity, read-only root, resource limits and restricted egress. Use a private network, mutual authentication and separate service identities. Scope credentials to the approved account. Forbid caller-selected destinations, cookie forwarding and account changes.
- Bind instance, provider, region, protocol and configuration version. Read capabilities, readiness and last authorization time without inference probes. Verify streaming, tools and usage visibility before listing models. Reject unsupported requirements explicitly.
- Tollarch would own identity, authorization, budget reservations, routing, settlement and audit. Each allowed attempt uses one account and destination. Return acceptance, usage certainty, bounded errors and recovery time. Stop on quota exhaustion, authorization failure, interrupted output or uncertain acceptance. Never switch accounts or billing. Revoke new calls, drain requests and stop. Log only necessary request IDs, status and metering.
