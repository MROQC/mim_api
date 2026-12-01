"""
@summary: Launching MIM Assistant rule using the Assistant's Web API.
This script will read in a csv file (system argument)
with the nid, the workflow name, and the patient list in MIM,
(the inputs prompted for in the web api)
and will launch the workflow for it.
Logging is used for errors and output to console.
@organization: MROQC
@author: Neha Bhomia
@Last Updated: 12/01/2026
"""

import csv
import os
import mim_api
import logging
import sys

logging.basicConfig(format='%(asctime)s-%(levelname)s-%(message)s', level=logging.INFO)


def read_params(csv_file):
    """
    :param csv_file: input file in csv format, containing columns nid, workflow name, patient list
    :return: list of rows, each a list of [nid, workflow name, patient list].
             Rows are kept in file order, so the same nid can appear on several rows.
    """
    # utf-8-sig strips the byte-order mark Excel adds to the start of CSVs
    with open(csv_file, mode='r', newline='', encoding='utf-8-sig') as inp:
        reader = csv.reader(inp)
        # strip spaces around cells so "PCI_Read_Rx " still matches the rule name
        rows = [[cell.strip() for cell in row] for row in reader]
        # skip blank lines, including Excel's ",," rows
        rows = [row for row in rows if any(row)]
    return rows


def run_workflow(rows, rpls, rules):
    """
    This function takes a list of rows of nid, workflow name and patient list and uses the
    functions in the MIM assistant python API to run the specified workflows on those nids.
    :param rows: a list of rows, each a list of [nid, workflow name, patient list]
    :param rpls, rules: MIM's RPLs and Assistant rules, from mim_api.get_rpls_and_rules()
    :return: the number of rows that failed (malformed rows count as failures).
    """
    succeeded, failed = 0, 0
    for row in rows:
        if len(row) < 3:
            logging.error("Skipping row with %s column(s), expected 3 (nid, workflow, source list): %s",
                          len(row), row)
            failed += 1
            continue
        nid, rule_input, list_input = row[0], row[1], row[2]
        try:
            mim_api.ask_mim(nid, rule_input, list_input, rpls, rules)
            logging.info(f"The code ran on nid: {nid}")
            succeeded += 1
        except Exception as e:
            logging.error("%s - Error occurred in row: %s", e, (nid, rule_input, list_input))
            failed += 1
    logging.info(f"workflows over: {succeeded} succeeded, {failed} failed")
    return failed


if __name__ == '__main__':
    # file path for the csv file with nids workflows and patient lists
    if len(sys.argv) != 2:
        print("usage: python main.py <csv_file>", file=sys.stderr)
        exit(2)
    file_path = sys.argv[1]
    # read the CSV first so a bad path fails immediately, before any network call
    try:
        rows = read_params(file_path)
    except UnicodeDecodeError:
        logging.error(f"Could not read CSV file {file_path}: it isn't UTF-8. "
                      "In Excel, use Save As > 'CSV UTF-8 (Comma delimited)'")
        exit(1)
    except (OSError, csv.Error) as e:
        logging.error(f"Could not read CSV file {file_path}: {e}")
        exit(1)
    if not rows:
        logging.error(f"CSV file {file_path} has no rows")
        exit(1)
    if os.environ.get('token', None) is None:
        logging.error("set a token")
        exit(1)
    logging.info("Token found")
    server = os.environ.get('server', 'localhost')
    port = os.environ.get('port', '17443')
    logging.info(f"Checking connection to {server}:{port}...")
    try:
        rpls, rules = mim_api.get_rpls_and_rules()
    except ValueError as e:
        logging.error(f"Connected to MIM server, but it reported a problem: {e}")
        exit(1)
    except Exception as e:
        logging.error(f"Could not connect to MIM server: {e}")
        exit(1)
    logging.info(f"Connected to MIM server, token accepted ({len(rpls)} RPL(s), {len(rules)} rule(s) found)")
    logging.info(f"Starting {len(rows)} workflow(s) from {file_path}")
    failed = run_workflow(rows, rpls, rules)
    if failed:
        logging.error(f"{failed} row(s) failed, see ERROR lines above")
        exit(1)
