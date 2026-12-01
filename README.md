# MIM API to initiate workflows

#### Author: @nehabhomia

## Overview
Python scripts that use the MIM Assistant Web API to launch Assistant workflows (rules) in bulk.
For each row of an input CSV, the script finds the named rule and the named patient list (RPL),
then starts the rule on the series whose `PatientID` matches the given NID.

| File | Purpose |
|------|---------|
| `main.py` | Entry point. Reads the CSV and launches one workflow per row. |
| `mim_api.py` | Thin wrapper around the MIM Assistant Web API (`/mim/api/v1/assistant/`). |
| `MIM_Software_Root_CA.cer` | MIM Software root CA, used to verify the server's TLS certificate. |

## Requirements

### 1. Python and dependencies
Python 3.10+ is required. Install the dependencies, ideally in a virtual environment:

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

### 2. CSV input file
A CSV file with **no header row**, where each row has three columns:

```
nid,workflow,source_list
```

- `nid`: the patient ID to run on (matched against the DICOM `PatientID` tag)
- `workflow`: the Assistant rule name, exactly as it appears in MIM
- `source_list`: the RPL (patient list) name, exactly as it appears in MIM

Example:

```csv
12345678,Contour QA,Research RPL
87654321,Dose Export,Research RPL
```

Rows run in file order. To run several workflows on one patient, add one row per workflow. Blank lines are skipped, and spaces around values are ignored.

### 3. Environment variables

| Variable | Required | Default | Description |
|----------|----------|---------|-------------|
| `token`  | yes | none | Bearer token for the MIM Assistant Web API |
| `server` | no  | `localhost` | Hostname of the MIM Assistant server |
| `port`   | no  | `17443` | Port of the MIM Assistant Web API |

```bash
export token="<your-bearer-token>"
export server="mim-assistant.example.org"
export port="17443"
```

## Execution

```bash
python main.py <file_path>
```

where `file_path` points to the CSV file described in Requirements #2. You can run it from any directory,
e.g. `python ~/PycharmProjects/mim_api/main.py input.csv`; `MIM_Software_Root_CA.cer` is found next to `main.py`.

Before running any rows, the script checks the CSV can be read, that a token is set, and that it can reach the
MIM server, then logs `Connected to MIM server, token accepted (...)`. If any of these fail it stops straight away.

The script launches every row in the CSV and logs each result to the console:
- `INFO ... The code ran on nid: <nid>`: the run request was submitted
- `ERROR ... Error occurred in row: (...)`: the row failed (for example, a rule or source list name that doesn't match MIM); the script carries on with the next row
- `INFO ... workflows over: N succeeded, M failed`: all rows have been processed

The script exits with status 0 if every row succeeded, and status 1 if any row failed (or it couldn't connect), so it can be checked from other scripts. Check the log for `ERROR` lines to see which rows failed.

## Troubleshooting
- **`set a token`**: the `token` environment variable is not set.
- **`HTTP 401: Unauthorized`**: the token is wrong or has expired. Get a new one and set `token` again.
- **`Could not connect to MIM server: ... timed out`**: the server isn't reachable from this machine. Check you're on the VPN or campus network, and that `server` and `port` are correct.
- **SSL / certificate errors**: check that `MIM_Software_Root_CA.cer` is still next to `main.py` and that the server's certificate is signed by the MIM Software root CA.
- **`it isn't UTF-8`**: re-save the CSV from Excel with Save As > *CSV UTF-8 (Comma delimited)*.
- **`Assistant rule '...' not found` / `Source list '...' not found`**: the workflow or source list name in the CSV doesn't match MIM. Names must match exactly (they are case-sensitive), and the source list must be an RPL. That row is skipped and nothing is submitted for it.
- **`There are no RPLs to search` / `There are no Assistant rules to run`**: MIM Assistant has no RPL or no rule configured (or the token's user can't see them). Configure one in MIM and run again.
