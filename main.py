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
    with open(csv_file, mode='r', newline='') as inp:
        reader = csv.reader(inp)
        rows = [row for row in reader]
    return rows


def run_workflow(rows):
    """
    This function takes a list of rows of nid, workflow name and patient list and uses the
    functions in the MIM assistant python API to run the specified workflows on those nids.
    :param rows: a list of rows, each a list of [nid, workflow name, patient list]
    :return: runs workflows. output successful or count of errors with error log.
    """
    for row in rows:
        nid, rule_input, list_input = row[0], row[1], row[2]
        try:
            mim_api.ask_mim(nid, rule_input, list_input)
            logging.info(f"The code ran on nid: {nid}")
        except Exception as e:
            logging.error("%s - Error occurred in row: %s", e, (nid, rule_input, list_input))
    return logging.info("workflows over")


if __name__ == '__main__':
    # file path for the csv file with nids workflows and patient lists
    file_path = str(sys.argv[1])
    if os.environ.get('token', None) is None:
        logging.error("set a token")
        exit(1)
    run_workflow(read_params(file_path))
