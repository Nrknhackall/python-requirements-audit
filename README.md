# python-requirements-audit

Offline line-by-line classifier for common `requirements.txt` declarations. It distinguishes exact `==` pins, version ranges, unpinned names, invalid lines, and unsupported pip options. It never installs or downloads packages.

## Requirements

Python 3.11 or newer. Standard library only.

## Usage

```powershell
python requirements_audit.py requirements.txt
python requirements_audit.py requirements.txt --json
python requirements_audit.py requirements.txt --strict
```

Markers after `;` are preserved in the report. Distribution names are checked against the Python packaging name format. This deliberately handles a simple requirements-file subset; include/constraint options, direct URLs, and continuation lines are reported as unsupported. Exit codes: 0 clean, 1 findings (or non-exact pins in strict mode), 2 unreadable file.

## Tests

```powershell
python -m unittest -v
```

## License

MIT. See [LICENSE](LICENSE).
