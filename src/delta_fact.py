"""Materialize the local BI claim fact as Delta and verify exact controls."""
from argparse import ArgumentParser
from collections import defaultdict
import csv
import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory

import pyarrow as pa
from pyarrow import csv as arrow_csv
from deltalake import DeltaTable, write_deltalake

REQUIRED = {
    'beneficiary_year_key': pa.string(), 'service_date': pa.date32(),
    'claim_type': pa.string(), 'claim_key': pa.string(),
    'segment': pa.string(), 'payment_cents': pa.int64(),
}


def source_controls(source):
    """Compute reference counts and integer-cent totals independently of Arrow."""
    totals = defaultdict(lambda: [0, 0])
    with source.open(newline='') as handle:
        for row in csv.DictReader(handle):
            key = (int(row['beneficiary_year_key'].split(':', 1)[0]), row['claim_type'])
            totals[key][0] += 1
            totals[key][1] += int(row['payment_cents'])
    return dict(totals)


def publish(source: Path, destination: Path) -> dict:
    if destination.exists():
        raise FileExistsError(f'Choose a new Delta directory: {destination}')
    reference = source_controls(source)
    if not reference:
        raise ValueError('No claim facts supplied')
    with source.open('rb') as handle:
        digest = hashlib.file_digest(handle, 'sha256').hexdigest()
    destination.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=destination.parent) as tmp:
        intermediate = Path(tmp) / 'fact'
        reader = arrow_csv.open_csv(source, convert_options=arrow_csv.ConvertOptions(
            column_types=REQUIRED, include_columns=list(REQUIRED)))
        write_deltalake(str(intermediate), reader, mode='error', partition_by=['claim_type'])
        table = DeltaTable(str(intermediate))
        observed = defaultdict(lambda: [0, 0])
        for batch in table.to_pyarrow_dataset().to_batches(
            columns=['beneficiary_year_key', 'claim_type', 'payment_cents']
        ):
            for year, kind, cents in zip(*(batch.column(i).to_pylist() for i in range(3))):
                key = (int(year.split(':', 1)[0]), kind)
                observed[key][0] += 1
                observed[key][1] += cents
        if reference != observed:
            raise RuntimeError('Delta differs from source coverage-year/type totals')
        result = {
            'source_sha256': digest, 'delta_version': table.version(),
            'controls': [{'coverage_year': year, 'claim_type': kind,
                          'segments': count, 'payment_cents': cents}
                         for (year, kind), (count, cents) in sorted(observed.items())],
        }
        intermediate.rename(destination)
    return result


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('destination', type=Path)
    args = parser.parse_args()
    print(json.dumps(publish(args.source, args.destination), indent=2))
