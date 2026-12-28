"""An entirely local, synthetic report with two limits and two gift batches."""
import argparse
from datetime import datetime, timedelta
from pathlib import Path

from export import UTC, iso, save


def example(now):
    day = now.replace(hour=0, minute=0, second=0, microsecond=0)
    return dict(
        origin='local_estimate', debit_order=['included', 'bonus', 'stop'],
        state='ok', observed_at=iso(now), valid_until=iso(now+timedelta(hours=2)), overage='off',
        windows=[
            dict(id='daily', kind='fixed', schedule='calendar', timezone='UTC', unit='requests', used=72, total=100,
                 start=iso(day), end=iso(day+timedelta(days=1))),
            dict(id='rolling', kind='rolling', unit='credits', used=240, total=500,
                 next_restore=iso(now+timedelta(minutes=40))),
        ],
        resets=[
            dict(id='standard', count=2, covers=['daily'], available=True, usable=1, automatic=True, restarts_period=False,
                 expires_at=iso(day+timedelta(days=7))),
            dict(id='gift', count=1, covers=['daily', 'rolling'], available=False, usable=0, automatic=False, restarts_period=True,
                 expires_at=iso(day+timedelta(days=2))),
        ])


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', required=True, type=Path)
    args = parser.parse_args()
    save(args.out, 'sample', 'workspace-grants', 'synthetic', example(datetime.now(UTC)))
