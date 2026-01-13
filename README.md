# Data Engineering Technical Assessment

## How to run

```bash
python pipeline.py --config config.json --output data/output_unified.csv
```

The unified output will be written to `data/output_unified.csv`.

## Configuration-driven ingestion

Partner settings live in `config.json`. Each partner defines:

- `file`: input file path (relative to `config.json`)
- `delimiter`: CSV delimiter
- `has_header`: whether the file contains a header row
- `column_mapping`: partner column name to standard field mapping
- `partner_code`: hardcoded identifier for the partner

The pipeline uses these settings to ingest and transform each partner without
hardcoded logic.

## Adding a new partner

1. Drop the new file in `data/` (or adjust `file` to point elsewhere).
2. Add a new entry under `partners` in `config.json` with the delimiter,
   column mapping, and `partner_code`.
3. Run the pipeline again; no code changes required.

## Standard output fields

The pipeline outputs:

- `external_id` (required; rows missing it can be dropped via config)
- `first_name` (Title Case)
- `last_name` (Title Case)
- `dob` (ISO-8601, `YYYY-MM-DD`)
- `email` (lowercase)
- `phone` (`XXX-XXX-XXXX`)
- `partner_code`

## Error handling

- Missing `external_id` can be dropped when `drop_missing_external_id` is true.
- Invalid dates/phone numbers are reported to stderr and left blank in output.
