[Home](../README.md) · [简体中文](upgrade-and-withdrawal.zh-CN.md)

# Upgrade or withdraw access

## Move installed plugins from Portico to Tollarch

Keep the original signed packages for the first restart. The gateway matches an installed entry by identity, signing key and payload digest. The filename is outside the signed payload. Signing today's declarations changes the payload, including the publisher name, and requires a separate review.

1. Pause collection and stop the old gateway as part of the [gateway upgrade](https://github.com/caoergou/tollarch/blob/main/docs/guide/upgrade-and-backup.md). If you use the Kiro example, record whether the timer was enabled and active. Run `systemctl disable --now portico-kiro-report.timer` and wait for its service to finish. Keep the old directory, reports and configuration for rollback.
2. From the parent of your original `bundles` directory, run this example on Linux. Adjust the paths first. It creates a fresh directory and copies the signed files byte for byte. If any step fails, keep the old configuration and retry with a fresh destination.

```sh
(
  set -eu
  old=./bundles
  new=./tollarch-bundles
  mkdir -m 0750 -- "$new"
  for src in "$old"/*.portico.json; do
    test -f "$src" && test ! -L "$src" || exit 1
    name=${src##*/}
    dst="$new/${name%.portico.json}.tollarch.json"
    cp -p -- "$src" "$dst"
    cmp -- "$src" "$dst"
  done
  mkdir -m 0750 -- "$new/reports"
)
```

3. Mount the original report directory read-only at the new `reports/` path. Keep source names and permissions. Give every gateway replica read access. Set `TOLLARCH_EXTENSION_DIR` to the new directory inside the gateway and carry over the same public key in `TOLLARCH_EXTENSION_PUBLIC_KEY`. For Compose, point `TOLLARCH_EXTENSION_HOST_DIR` to the new host directory. Keep private signing keys offline.
4. Check the installed entries, publisher, key fingerprint, digest, report links and latest readings before resuming traffic. The original publisher will still say **Portico**. If a package differs, keep it paused and review it separately. Run only one collector per source. For Kiro, make sure `ConditionPathExists` and `--input` both point at the CSV delivered by the sync job. Point both `--out` and `ReadWritePaths` in the [new service](runtime.md) at the host directory backing that report mount. Check that the collector can write there and the gateway can read the resulting file. Verify that one manual run updates the report timestamp. If the old timer was enabled and active, run `systemctl enable --now tollarch-kiro-report.timer`. Otherwise preserve the previous schedule.
5. To roll back Kiro, run `systemctl disable --now tollarch-kiro-report.timer` and wait for its service to finish. Restore the previous gateway and database together as described in the gateway guide, then reconnect the original directory and report mount. Verify readings and restore the previous collection schedule. For a previously enabled and active Kiro timer, run `systemctl enable --now portico-kiro-report.timer`.

## Pause or remove a reader

Pausing automatic reads still allows a page visit to read the file. Disabling the entry stops both reads and preserves links. Disconnect reports before removing the entry. Neither action changes report files. [Stop the collector separately](runtime.md).

A missing or changed package pauses reads. To upgrade, disconnect reports, remove the old reader, review the replacement and install it. Check the signature, differences, dependencies, terms and permissions. A key change needs review even with identical content. Reconnect verified reports. Replacing an account key, provider or endpoint detaches that account.

## Stop calls or change the preset

1. Review dependent accounts. Disable the preset to stop new calls through it. Add no accounts while disabled. Accepted requests may finish and consume quota.
2. To revoke permission, open **Providers → Subscriptions**, find the account under distribution permissions and choose **Withdraw access**. Withdraw dependent approvals before removal. Replacing files never grants or withdraws model permissions.
3. Keep the same identity and permission across versions. Review the new target and terms. Follow the [replacement procedure](https://github.com/caoergou/tollarch/blob/main/docs/api.md#author-a-provider-preset). To roll back, stage the original signed artifact and repeat review.
4. Changing versions or enabling the preset creates a new activation. Update the agreement reference and approve again. Rollback cannot restore revoked approvals.
