[Home](../README.md) · [简体中文](upgrade-and-withdrawal.zh-CN.md)

# Upgrade or withdraw access

## Pause or remove a reader

Pausing automatic reads still allows a page visit to read the file. Disabling the entry stops both reads and preserves links. Disconnect reports before removing the entry. Neither action changes report files. [Stop the collector separately](runtime.md).

A missing or changed package pauses reads. To upgrade, disconnect reports, remove the old reader, review the replacement and install it. Check the signature, differences, dependencies, terms and permissions. A key change needs review even with identical content. Reconnect verified reports. Replacing an account key, provider or endpoint detaches that account.

## Stop calls or change the preset

1. Review dependent accounts. Disable the preset to stop new calls through it. Add no accounts while disabled. Accepted requests may finish and consume quota.
2. To revoke permission, open **Providers → Subscriptions**, find the account under distribution permissions and choose **Withdraw access**. Withdraw dependent approvals before removal. Replacing files never grants or withdraws model permissions.
3. Keep the same identity and permission across versions. Review the new target and terms. Follow the [replacement procedure](https://github.com/caoergou/tollarch/blob/main/docs/api.md#author-a-provider-preset). To roll back, stage the original signed artifact and repeat review.
4. Changing versions or enabling the preset creates a new activation. Update the agreement reference and approve again. Rollback cannot restore revoked approvals.
