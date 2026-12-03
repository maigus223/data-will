# Tests

`invalid/` holds documents that are wrong on purpose, one mistake per file
(unknown reference, bad date, bad version, duplicate id...). The validator must
reject every one of them:

```bash
python3 scripts/validate.py --expect-fail tests/invalid/*.json
```

CI runs this on every push, so a change that makes the validator more lenient
by accident is caught.
