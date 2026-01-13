#!/usr/bin/env python3
import argparse
import csv
import json
import sys
from datetime import datetime
from pathlib import Path

STANDARD_FIELDS = [
    "external_id",
    "first_name",
    "last_name",
    "dob",
    "email",
    "phone",
    "partner_code",
]

DATE_FORMATS = ["%m/%d/%Y", "%Y-%m-%d"]


def parse_date(value):
    value = (value or "").strip()
    if not value:
        return ""
    for fmt in DATE_FORMATS:
        try:
            return datetime.strptime(value, fmt).date().isoformat()
        except ValueError:
            continue
    return ""


def normalize_phone(value):
    digits = "".join(ch for ch in (value or "") if ch.isdigit())
    if len(digits) == 11 and digits.startswith("1"):
        digits = digits[1:]
    if len(digits) != 10:
        return ""
    return f"{digits[0:3]}-{digits[3:6]}-{digits[6:10]}"


def title_case(value):
    return (value or "").strip().title()


def normalize_email(value):
    return (value or "").strip().lower()


def read_partner_rows(partner_name, partner_config, base_dir):
    file_path = base_dir / partner_config["file"]
    delimiter = partner_config["delimiter"]
    has_header = partner_config.get("has_header", True)
    if not file_path.exists():
        raise FileNotFoundError(f"Missing file for {partner_name}: {file_path}")

    with file_path.open(newline="") as handle:
        if has_header:
            reader = csv.DictReader(handle, delimiter=delimiter)
            for row in reader:
                yield row
        else:
            columns = partner_config.get("columns")
            if not columns:
                raise ValueError(f"Missing columns definition for {partner_name}")
            reader = csv.reader(handle, delimiter=delimiter)
            for row in reader:
                yield {col: value for col, value in zip(columns, row)}


def transform_row(raw_row, mapping, partner_code):
    extracted = {field: raw_row.get(mapping[field], "") for field in mapping}
    return {
        "external_id": (extracted.get("external_id", "") or "").strip(),
        "first_name": title_case(extracted.get("first_name", "")),
        "last_name": title_case(extracted.get("last_name", "")),
        "dob": parse_date(extracted.get("dob", "")),
        "email": normalize_email(extracted.get("email", "")),
        "phone": normalize_phone(extracted.get("phone", "")),
        "partner_code": partner_code,
    }


def load_config(config_path):
    with config_path.open() as handle:
        return json.load(handle)


def process_partners(config_path, output_path):
    config = load_config(config_path)
    drop_missing_external_id = config.get("drop_missing_external_id", False)
    partners = config.get("partners", {})
    if not partners:
        raise ValueError("No partners defined in config")

    rows_written = 0
    rows_skipped = 0

    with output_path.open("w", newline="") as output_handle:
        writer = csv.DictWriter(output_handle, fieldnames=STANDARD_FIELDS)
        writer.writeheader()

        for partner_name, partner_config in partners.items():
            mapping = partner_config.get("column_mapping", {})
            partner_code = partner_config.get("partner_code", partner_name)
            base_dir = config_path.parent

            for raw_row in read_partner_rows(partner_name, partner_config, base_dir):
                row = transform_row(raw_row, mapping, partner_code)
                if drop_missing_external_id and not row["external_id"]:
                    rows_skipped += 1
                    print(
                        f"Skipping row from {partner_name} with missing external_id: {raw_row}",
                        file=sys.stderr,
                    )
                    continue
                if row["dob"] == "" and raw_row.get(mapping.get("dob", ""), ""):
                    print(
                        f"Invalid dob format for {partner_name}: {raw_row}",
                        file=sys.stderr,
                    )
                if row["phone"] == "" and raw_row.get(mapping.get("phone", ""), ""):
                    print(
                        f"Invalid phone format for {partner_name}: {raw_row}",
                        file=sys.stderr,
                    )
                writer.writerow(row)
                rows_written += 1

    return rows_written, rows_skipped


def main():
    parser = argparse.ArgumentParser(description="Eligibility ingestion pipeline")
    parser.add_argument(
        "--config",
        default="config.json",
        type=Path,
        help="Path to partner config JSON",
    )
    parser.add_argument(
        "--output",
        default="data/output_unified.csv",
        type=Path,
        help="Path to write unified output CSV",
    )
    args = parser.parse_args()

    rows_written, rows_skipped = process_partners(args.config, args.output)
    print(
        f"Wrote {rows_written} rows to {args.output}. Skipped {rows_skipped} rows.",
        file=sys.stderr,
    )


if __name__ == "__main__":
    main()
