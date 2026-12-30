"""Normalize only authorized usage data into the Tollarch report directory."""
import argparse
import csv
import fcntl
from datetime import datetime, timedelta, timezone
from decimal import Decimal
import hashlib
import http.client
import json
import math
import os
from pathlib import Path
import re
import sys
import tempfile

UTC = timezone.utc


def iso(value):
    precision = ('microseconds' if value.microsecond % 1000 else
                 'milliseconds' if value.microsecond else 'seconds')
    return value.astimezone(UTC).isoformat(timespec=precision).replace('+00:00', 'Z')


def number(s):
    n = float(s)
    if not math.isfinite(n) or n < 0:
        raise ValueError('invalid quantity')
    return n


def kiro(stream):
    """One complete organization export per client/day, including every row once."""
    rows = list(csv.DictReader(stream))
    days = {datetime.strptime(row['Date'], '%Y-%m-%d').replace(tzinfo=UTC) for row in rows}
    clients = {r.get('Client_Type') for r in rows}
    if (len(days) != 1 or len(clients) != 1 or not all(r['UserId'] for r in rows)
            or len({r['UserId'] for r in rows}) != len(rows)):
        raise ValueError('expected one client and one daily export')
    day, = days
    over = {r['Overage_Enabled'].lower() for r in rows}
    if not over <= {'true', 'false'}:
        raise ValueError('unknown overage setting')
    windows = [dict(id='daily', kind='usage', unit='credits',
                    used=sum(number(row['Credits_Used']) for row in rows),
                    start=iso(day), end=iso(day + timedelta(days=1)))]
    if 'true' in over:
        windows.append(dict(windows[0], id='overage', used=sum(
            number(row['Overage_Credits_Used']) for row in rows
            if row['Overage_Enabled'].lower() == 'true')))
    end = day + timedelta(days=1)
    return dict(state='ok', observed_at=iso(end), valid_until=iso(end+timedelta(hours=36)),
                overage='unknown' if len(over) != 1 else ('on' if 'true' in over else 'off'), windows=windows)


def minimax(data, now):
    if data['base_resp']['status_code'] != 0:
        raise ValueError('provider refused the usage request')
    row, = data['model_remains']
    if row['model_name'] != 'general':
        raise ValueError('unexpected allowance')
    windows = []
    for span, key, hours in [('interval', 'end_time', 5), ('weekly', 'weekly_end_time', 168)]:
        prefix = 'current_' + span
        status = row[prefix+'_status']
        if status == 3:
            continue
        used = row[prefix+'_used_percent']
        if status not in (1, 2) or not used.endswith('%') or row[prefix+'_total_percent'] != '100%':
            raise ValueError('unknown percentage')
        end = datetime.fromtimestamp(number(row[key])/1000, UTC)
        amount = number(used[:-1])
        if amount > 100 or not (now < end <= now + timedelta(hours=hours)):
            raise ValueError('invalid window')
        windows.append(dict(id=span, unit='percent', kind='fixed', used=amount, total=100,
                            start=iso(end-timedelta(hours=hours)), end=iso(end), blocked=status == 2))
    if not windows:
        raise ValueError('no reported windows')
    return dict(state='ok', observed_at=iso(now), valid_until=iso(now+timedelta(minutes=10)),
                windows=windows, overage='unknown')


def milliseconds(value):
    if type(value) is not int or not 0 < value < 253402300800000:
        raise ValueError('invalid timestamp')
    return datetime.fromtimestamp(value / 1000, UTC)


def snapshot(now, windows, state='ok'):
    return dict(state=state, observed_at=iso(now), valid_until=iso(now+timedelta(minutes=10)),
                windows=windows, overage='unknown')


def check_time(observed, now):
    if not observed <= now < observed + timedelta(minutes=10):
        raise ValueError('future or stale measurement')


def credits(value):
    if not isinstance(value, str) or not re.fullmatch('[0-9]{1,16}', value) or int(value) > 10**15:
        raise ValueError('invalid credits')
    return int(value)


def stepfun(data, now):
    """A personal Step Plan snapshot. Never copy the user or subscription identifiers."""
    observed = milliseconds(data['observed_at_ms'])
    check_time(observed, now)
    plan, quota = data['plan'], data['quota']
    if (type(data['schema_version']) is not int or data['schema_version'] != 1
            or data['scope'] != 'personal_account'):
        raise ValueError('unsupported scope')
    if (plan.get('family') == 'none' and plan.get('subscription') is None
            and quota.get('allowed') is False and quota.get('reason') == 'no_active_subscription'):
        return snapshot(observed, [], 'unavailable')
    if plan.get('family') != 'token':
        raise ValueError('unsupported plan')
    if plan['state'] != 'known' or quota['state'] != 'known':
        return snapshot(observed, [], 'unavailable')
    bucket, = quota['credit_buckets']
    if (bucket['type'] != 'subscription' or quota['windows'] != []
            or type(quota['allowed']) is not bool):
        raise ValueError('unsupported credit bucket')
    total, remaining = credits(bucket['total']), credits(bucket['remaining'])
    if remaining > total:
        raise ValueError('inconsistent balance')
    expires = milliseconds(bucket['expires_at_ms'])
    subscription_end = milliseconds(plan['subscription']['expires_at_ms'])
    if subscription_end <= now:
        return snapshot(observed, [], 'unavailable')
    reset = bucket['resets_at_ms']
    # A subscription term does not set or renew its bucket balance.
    end = min(expires, milliseconds(reset)) if reset is not None else expires
    if end <= now:
        raise ValueError('outdated bucket')
    report = snapshot(observed, [dict(id='subscription', unit='credits', total=total, used=total-remaining,
                                      kind='resetting' if end < expires else 'expiring',
                                      end=iso(end), blocked=not quota['allowed'])])
    report['valid_until'] = iso(min(subscription_end, observed + timedelta(minutes=10)))
    return report


def nanogpt(data, observed):
    """Use independent management API counters, never the billing period or a guessed start."""
    if (data['active'] is not True or data['state'] != 'active' or data.get('degraded')
            or data.get('usageUnits') == 'tokens'):
        return snapshot(observed, [], 'unavailable')
    windows = []
    for field, name, unit in [('dailyInputTokens', 'daily', 'input-tokens'),
                              ('weeklyInputTokens', 'weekly', 'input-tokens'),
                              ('dailyImages', 'daily-images', 'images')]:
        total, usage = data['limits'].get(field), data.get(field)
        if usage is not None and usage.get('degraded'):
            return snapshot(observed, [], 'unavailable')
        if total is None or usage is None:
            continue
        used, remaining = usage['used'], usage['remaining']
        if not all(type(x) is int and 0 <= x <= 10**15 for x in (used, remaining, total)):
            raise ValueError('invalid usage')
        end = milliseconds(usage['resetAt'])
        if remaining != max(0, total-used) or end <= observed:
            raise ValueError('inconsistent quota')
        windows.append(dict(id=name, kind='resetting', unit=unit, used=used, total=total, end=iso(end)))
    return snapshot(observed, windows, 'ok' if windows else 'unavailable')


def timestamp(value):
    if not isinstance(value, str) or 'T' not in value:
        raise ValueError('missing ISO timestamp')
    t = datetime.fromisoformat(value.replace('Z', '+00:00'))
    if t.tzinfo is None:
        raise ValueError('missing timezone')
    return t.astimezone(UTC)


def tencent(data, observed):
    """DescribeTokenPlan reports a shared remainder and separate key allocations."""
    response = data['Response']
    if not isinstance(response, dict) or any(k in response for k in ('ApiKey', 'Error', 'ApiKeyInfo')):
        raise ValueError('expected a package response')
    unit = {'enterprise': 'credits', 'enterprise-auto': 'tokens'}.get(response.get('ProductType'))
    if not unit:
        raise ValueError('unknown enterprise plan')
    resource = response.get('PrepayResourceID')
    scope = {}
    if isinstance(resource, str) and resource.strip():
        raw = json.dumps(['tencent-token-plan', response['ProductType'], resource]).encode()
        scope['entitlement_ref'] = 'package-' + hashlib.sha256(raw).hexdigest()[:32]
    if response['Status'] != 'enable' or response['StopReason'] not in ('NORMAL', '', 'none'):
        return dict(snapshot(observed, [], 'unavailable'),
                    withdrawn=bool(scope) and response['Status'] == 'disable', **scope)

    package = response['PackageInfo']
    cycle = response['TokenSummary']
    start = timestamp(cycle['CycleStartTime'])
    cycle_end = timestamp(cycle['CycleEndTime'])
    expiry = timestamp(package['ExpireTime'])
    end = min(cycle_end, expiry)
    total = credits(package['SharedPool'])
    used = credits(package['SharedUsed'])
    if not start <= observed < end or used > total:
        raise ValueError('inconsistent shared pool or cycle')
    if 'StartTime' in package and timestamp(package['StartTime']) > observed:
        raise ValueError('inactive package')
    if 'CycleQuota' in package and total > credits(package['CycleQuota']):
        raise ValueError('inconsistent shared capacity')
    if 'CurrentCycle' in package and 'CycleSeq' in cycle and package['CurrentCycle'] != cycle['CycleSeq']:
        raise ValueError('stale billing cycle')
    window = dict(id='shared', unit=unit, total=total, used=used, end=iso(end))
    if expiry <= cycle_end:
        window.update(kind='expiring')
    else:
        window.update(kind='fixed', start=iso(start))
    return dict(snapshot(observed, [window]), **scope)


def integer(value):
    if type(value) is not int or not 0 <= value <= 10**15:
        raise ValueError('invalid count')
    return value


def shared_credits(value):
    # The package API declares a JSON number. Keep counts and pagination strict.
    if type(value) not in (int, float, Decimal) or not 0 <= value <= 10**15:
        raise ValueError('invalid shared credits')
    return Decimal(str(value))


def check_credit_precision(exact, projected):
    # Compare with the original decimal before any rounding to float64.
    if (exact > 0 and projected <= 0) or abs(Decimal(str(projected))-exact) > Decimal('0.00005'):
        raise ValueError('cannot represent credits')


def unique_ref(seen, value):
    if not isinstance(value, str) or not value.strip() or value in seen:
        raise ValueError('missing or repeated package reference')
    seen.add(value)


class SharedCredits(dict):
    # Local evidence only. Never publish a roster of unrelated packages.
    def __init__(self, report, stopped):
        super().__init__(report)
        self.stopped = frozenset(stopped)


def bailian(data, observed):
    """ListSubscriptionSharedPackages, never individual seat balances."""
    page = data['Data']
    items = page['Items']
    if (data.get('Success') is not True or integer(page['PageNo']) != 1 or
            not isinstance(items, list) or integer(page['Total']) != len(items) or
            integer(page['PageSize']) < max(1, len(items))):
        raise ValueError('need a complete shared package page')
    packages, cycles, windows, stopped = set(), set(), [], set()
    for item in items:
        unique_ref(packages, item['InstanceCode'])
        package = hashlib.sha256(('bailian-team:' + item['InstanceCode']).encode()).hexdigest()[:24]
        if item['Status'] in ('STOP', 'LIMIT', 'RELEASE', 'REFUNDED'):
            stopped.add(package)
            continue
        if item['Status'] == 'CREATING':
            continue
        rows = item['EquityList']
        if item['Status'] != 'NORMAL' or not isinstance(rows, list) or not rows:
            raise ValueError('unsupported package state')
        for row in rows:
            unique_ref(cycles, row['CycleInstanceId'])
            if row['EquityType'] != 'CREDITS' or len(windows) >= 32:
                raise ValueError('unsupported entitlement')
            total = shared_credits(row['CycleTotalValue'])
            left = shared_credits(row['CycleSurplusValue'])
            start, end = (milliseconds(row[field]) for field in ('CycleStartTime', 'CycleEndTime'))
            if start.year < 2000 or not start <= observed < end or left > total:
                raise ValueError('inconsistent shared credits or dates')
            # Tollarch derives remaining credits from two float64 quantities.
            # Reject a lossy subtraction before it can signal false exhaustion.
            used = float(total-left)
            restored = float(total)-used
            check_credit_precision(total, float(total))
            check_credit_precision(total-left, used)
            check_credit_precision(left, restored)
            # Use an opaque per-cycle reference. Reordering the page must
            # never look like a new allocation or move a balance.
            identity = json.dumps(['bailian-team', item['InstanceCode'], row['CycleInstanceId']]).encode()
            ref = hashlib.sha256(identity).hexdigest()[:24]
            windows.append(dict(id='credit-'+package+'-'+ref, unit='credits', kind='expiring',
                                used=used, total=float(total), end=iso(end)))
    windows.sort(key=lambda w: (timestamp(w['end']), w['id']))
    return SharedCredits(snapshot(observed, windows, 'ok' if windows else 'unavailable'), stopped)


TEAM_EXPORTS = {'tencent-token-plan': tencent, 'bailian-team': bailian}


def unique_fields(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError('duplicate response field')
    return result


def read_json(stream, *, parse_float=float):
    body = stream.read(65537)
    if len(body) > 65536:
        raise ValueError('usage response too large')
    return json.loads(body, object_pairs_hook=unique_fields, parse_float=parse_float)


# The isolated collector can only query these two official reporting paths.
# File-only plugins have no entry and cannot access an API credential.
API = {
    'minimax-m-plan': ('api.minimax.io', '/backend/account/token_plan/remains_percent',
                       'MINIMAX_MPLAN_KEY', minimax),
    'nanogpt-usage': ('nano-gpt.com', '/api/management/v1/subscription/usage',
                      'NANOGPT_MANAGEMENT_TOKEN', nanogpt),
}


def read_file(plugin, path, captured, now):
    with path.open('rb') as stream:
        data = read_json(stream, parse_float=Decimal if plugin == 'bailian-team' else float)
    invalid_key = plugin == 'stepfun-token' and data.get('error', {}).get('type') == 'invalid_api_key'
    if plugin == 'stepfun-token' and not invalid_key:
        if captured:
            raise ValueError('observation time supplied by provider')
        return stepfun(data, now)
    if not captured:
        raise ValueError('missing observation time')
    observed = datetime.fromisoformat(captured.replace('Z', '+00:00'))
    if observed.tzinfo is None:
        raise ValueError('observation time requires a timezone')
    observed = observed.astimezone(UTC)
    check_time(observed, now)
    if invalid_key:
        return snapshot(observed, [], 'reauth')
    if plugin in TEAM_EXPORTS:
        return TEAM_EXPORTS[plugin](data, observed)
    return API[plugin][3](data, observed)


def minimax_file(path, captured, now):
    return read_file('minimax-m-plan', path, captured, now)


def read_minimax(now):
    return read_api('minimax-m-plan', now)


def read_api(plugin, now):
    if plugin not in API:
        raise ValueError('no usage API')
    host, path, variable, parse = API[plugin]
    key = os.environ[variable]
    if not re.fullmatch(r'[!-~]+', key) or (
            plugin == 'nanogpt-usage' and not key.startswith('sk-nano-mgmt-')):
        raise ValueError('invalid key')
    conn = http.client.HTTPSConnection(host, timeout=10)
    try:
        conn.request('GET', path, headers={'Authorization': 'Bearer '+key})
        response = conn.getresponse()
        if response.status in (401, 403):
            return snapshot(now, [], 'reauth')
        if response.status != 200:
            raise ValueError('usage unavailable')
        return parse(read_json(response), now)
    finally:
        conn.close()


def publication(report, *, live, allowance_ref=None, window=None):
    """Identify how the data was observed without granting any capability."""
    out = dict(report, origin='provider_api' if live else 'import')
    if window is not None:
        if not re.fullmatch(r'credit-[a-f0-9]{24}-[a-f0-9]{24}', window):
            raise ValueError('invalid package window')
        matches = [w for w in out['windows'] if w['id'] == window and w['kind'] == 'expiring']
        if len(matches) > 1:
            raise ValueError('ambiguous entitlement')
        if not matches:
            out['state'] = 'unavailable'
            if isinstance(report, SharedCredits) and window.split('-')[1] in report.stopped:
                out['withdrawn'] = True
        out['entitlement_ref'] = window
        out['windows'] = matches
    elif len(out['windows']) == 1 and out['windows'][0].get('id', '').startswith('credit-'):
        out['entitlement_ref'] = out['windows'][0]['id']
    if allowance_ref is not None:
        if len(out['windows']) > 1 and any(w['kind'] == 'expiring' for w in out['windows']):
            raise ValueError('select one independent allowance first')
        if not re.fullmatch(r'limit_[0-9a-f]{32}', allowance_ref):
            raise ValueError('invalid allowance reference')
        if report['state'] == 'ok' and not any(w['kind'] != 'usage' for w in report['windows']):
            raise ValueError('historical usage has no live allowance')
        if out['state'] == 'ok' and not out.get('entitlement_ref'):
            raise ValueError('reader has no verifiable resource identity')
        out['allowance_ref'] = allowance_ref
    return out


def save(directory, name, plugin, resource, report, *, group_readable=False):
    if not all(re.fullmatch(r'[a-z][a-z0-9-]{0,63}', name) for name in (name, resource)):
        raise ValueError('use non-sensitive slugs')
    if not re.fullmatch(r'[a-z][a-z0-9-]{0,63}', plugin):
        raise ValueError('invalid provider package')
    plugin += '.usage'
    directory.mkdir(parents=True, exist_ok=True)
    # Lock the stable publication directory. Locking the replaced file
    # would let a second writer compare against a superseded inode.
    dest = directory / (name+'.usage.json')
    fd = os.open(directory, os.O_RDONLY | os.O_DIRECTORY)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX)
        previous = None
        if dest.exists():
            with dest.open('rb') as stream:
                previous = read_json(stream)
            if ((previous['plugin'], previous['resource']) != (plugin, resource)
                    or previous.get('allowance_ref') != report.get('allowance_ref')):
                raise ValueError('use a distinct source for each resource')
        if report.get('allowance_ref'):
            identity = report.get('entitlement_ref')
            if plugin == 'bailian-team.usage':
                windows = [w['id'] for w in report['windows']]
                if report['state'] == 'unavailable' and not windows and previous and identity is None:
                    identity = previous.get('entitlement_ref')
                    report = dict(report, entitlement_ref=identity)
                if windows != ([identity] if report['state'] == 'ok' else []) or not windows and not previous:
                    raise ValueError('need a verified package cycle')
            if not identity or previous and previous.get('entitlement_ref') != identity:
                raise ValueError('review the new entitlement in a separate source')
        data = json.dumps(dict(report, plugin=plugin, resource=resource), allow_nan=False).encode()
        if len(data) > 32768:
            raise ValueError('report too large')
        if previous:
            old = datetime.fromisoformat(previous['observed_at'].replace('Z', '+00:00'))
            new = datetime.fromisoformat(report['observed_at'].replace('Z', '+00:00'))
            if old > new or (old == new and previous != json.loads(data)):
                raise ValueError('older or conflicting observation')
        with tempfile.NamedTemporaryFile(dir=directory, delete=False) as out:
            tmp = Path(out.name)
            try:
                out.write(data)
                out.flush()
                if group_readable:
                    os.fchmod(out.fileno(), 0o640)
                tmp.replace(dest)
            finally:
                tmp.unlink(missing_ok=True)
    finally:
        os.close(fd)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('plugin', choices=['kiro-report', 'stepfun-token', *TEAM_EXPORTS, *API])
    parser.add_argument('--input', type=Path)
    parser.add_argument('--observed-at', help='original capture time with timezone for saved API responses')
    parser.add_argument('--group-readable', action='store_true', help='publish mode 0640 for a dedicated reader group')
    parser.add_argument('--out', required=True, type=Path)
    parser.add_argument('--source', required=True)
    parser.add_argument('--resource', required=True)
    parser.add_argument('--allowance-ref', help='optional verified allowance reference from Tollarch')
    parser.add_argument('--window', help='select one Bailian package cycle by its exported credit-… reference')
    args = parser.parse_args()
    if args.window is not None and args.plugin != 'bailian-team':
        parser.error('--window is only for independent Bailian packages')
    if args.observed_at and (args.plugin == 'kiro-report' or not args.input):
        parser.error('--observed-at requires a saved API response or StepFun authorization error')
    if (args.plugin in API or args.plugin in TEAM_EXPORTS) and args.input and not args.observed_at:
        parser.error('saved API responses require --observed-at with a timezone')
    if args.plugin not in API and not args.input:
        parser.error('this reader requires --input')
    if args.allowance_ref is not None and (args.plugin not in TEAM_EXPORTS
            or not re.fullmatch(r'limit_[0-9a-f]{32}', args.allowance_ref)):
        parser.error('use a valid allowance reference only for a balance reader')
    if args.plugin == 'bailian-team' and args.allowance_ref and not args.window:
        parser.error('choose the verified package cycle with --window')
    now = datetime.now(UTC)
    try:
        if args.plugin == 'kiro-report':
            with args.input.open(encoding='utf-8-sig', newline='') as stream:
                report = kiro(stream)
        elif args.input:
            report = read_file(args.plugin, args.input, args.observed_at, now)
        else:
            report = read_api(args.plugin, now)
        report = publication(report, live=args.input is None, allowance_ref=args.allowance_ref, window=args.window)
        save(args.out, args.source, args.plugin, args.resource, report, group_readable=args.group_readable)
    except Exception:
        sys.exit('Report not updated. Verify source, authorization, schema and timestamps.')
    if report['state'] == 'unavailable':
        sys.exit('Usage unavailable. Check plan status and supported quotas.')
    if report['state'] != 'ok':
        sys.exit('Refresh authorization with the provider.')


if __name__ == '__main__':
    main()
