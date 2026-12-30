"""Sign a declarative provider package. Never copies a private key into the bundle."""
import argparse
from datetime import date
from urllib.parse import urlsplit
import base64
import json
from pathlib import Path
import re
import subprocess
import tempfile


def slug(value):
    return isinstance(value, str) and re.fullmatch('[a-z][a-z0-9-]{0,63}', value)


def label(value):
    return (isinstance(value, str) and value and value.isprintable() and value.strip() == value
            and len(value.encode()) <= 96)


def validate_provider(entry):
    if (set(entry) != {'id', 'name', 'aliases', 'kind', 'contract', 'subtype', 'vendor',
                       'product', 'regions', 'terms', 'reviewed', 'capabilities'}
            or type(entry['contract']) is not int or entry['contract'] != 1
            or entry['subtype'] != 'subscription' or not label(entry['name'])
            or not slug(entry['vendor']) or not slug(entry['product'])):
        raise ValueError('Invalid provider entry')
    regions, aliases = entry['regions'], entry['aliases']
    if (not isinstance(aliases, list) or len(aliases) > 16 or not all(map(label, aliases))
            or not isinstance(regions, list) or not 1 <= len(regions) <= 16
            or not all(map(slug, regions)) or len(set(regions)) != len(regions)
            or 'standalone' in regions and len(regions) != 1):
        raise ValueError('Invalid aliases or regions')
    link = urlsplit(entry['terms'])
    if (link.scheme != 'https' or not link.hostname or link.username is not None
            or link.query or link.fragment or len(entry['terms'].encode()) > 512
            or date.fromisoformat(entry['reviewed']).isoformat() != entry['reviewed']):
        raise ValueError('Invalid terms or review date')
    if entry['capabilities'] == {'inference': {'driver': 'host-preset', 'preset': 'tencent-token-plan'}}:
        if (entry['vendor'] != 'tencent-tokenhub' or entry['product'] != 'enterprise'
                or regions != ['china']
                or entry['terms'] != 'https://cloud.tencent.com/document/product/1823/130659'):
            raise ValueError('Provider or region differs from the reviewed host preset')
        return
    if not any(entry['capabilities'] == {'usage.read': {'driver': 'local-report-v1', 'source': source}}
               for source in ('api', 'export')):
        raise ValueError('Unsupported provider permission')


VALIDATORS = {'provider': validate_provider}


def validate(spec):
    if (not isinstance(spec, dict) or set(spec) != {'schema', 'id', 'version', 'publisher', 'entries'}
            or type(spec['schema']) is not int or spec['schema'] != 2 or not slug(spec['id'])
            or not label(spec['publisher']) or not isinstance(spec['version'], str)
            or not re.fullmatch(r'[0-9]{1,5}\.[0-9]{1,5}\.[0-9]{1,5}', spec['version'])
            or not isinstance(spec['entries'], list) or not 1 <= len(spec['entries']) <= 32):
        raise ValueError('Invalid plugin package')
    ids = set()
    for entry in spec['entries']:
        if (not isinstance(entry, dict) or not slug(entry.get('id')) or entry['id'] in ids
                or not slug(entry.get('kind')) or entry['kind'] not in VALIDATORS):
            raise ValueError('Invalid or repeated plugin entry')
        ids.add(entry['id'])
        VALIDATORS[entry['kind']](entry)
        if entry['kind'] == 'provider':
            # Keep released entry identities stable even across versions.
            ref = (spec['id'], entry['id'])
            preset = ('tencent-enterprise', 'guangzhou')
            if ('inference' in entry['capabilities']) != (ref == preset):
                raise ValueError('Use a separate, reviewed identity for each provider permission')


def unique_fields(pairs):
    if len(dict(pairs)) != len(pairs):
        raise ValueError('Duplicate field')
    return dict(pairs)


def sign(path, key, destination):
    payload = path.read_bytes()
    spec = json.loads(payload, object_pairs_hook=unique_fields)
    validate(spec)
    if len(payload) > 24000:
        raise ValueError('Package too large')
    destination.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        src = Path(tmp, 'payload')
        src.write_bytes(payload)
        signature = subprocess.check_output(['openssl', 'pkeyutl', '-sign', '-rawin',
                                            '-inkey', str(key), '-in', str(src)])
    if len(signature) != 64:
        raise ValueError('Expected Ed25519')
    data = {k: base64.b64encode(v).decode('ascii')
            for k, v in [('payload', payload), ('signature', signature)]}
    target = destination / (spec['id'] + '.tollarch.json')
    with tempfile.NamedTemporaryFile(dir=destination, delete=False, mode='w') as output:
        json.dump(data, output)
    Path(output.name).replace(target)
    print(target.name)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--key', required=True, type=Path)
    parser.add_argument('--out', required=True, type=Path)
    parser.add_argument('declaration', nargs='+', type=Path)
    args = parser.parse_args()
    for declaration in args.declaration:
        sign(declaration, args.key, args.out)
