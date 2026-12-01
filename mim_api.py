"""
@summary: Utilised the MIMAssistant's Web API by Daniel Parvin
from MIM Software, Inc.
@author: Daniel Parvin and Neha Bhomia
"""

import sys
import json
import ssl
import requests
import os
from requests.adapters import HTTPAdapter

CA_CERT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'MIM_Software_Root_CA.cer')


class _MimAdapter(HTTPAdapter):
    """Verify the server against the MIM root CA, without Python 3.13+'s strict
    X.509 checks: MIM's generated server certificate lacks an Authority Key
    Identifier, which strict mode rejects. The chain and hostname are still verified."""

    def init_poolmanager(self, *args, **kwargs):
        ctx = ssl.create_default_context(cafile=CA_CERT)
        ctx.verify_flags &= ~getattr(ssl, 'VERIFY_X509_STRICT', 0)
        kwargs['ssl_context'] = ctx
        super().init_poolmanager(*args, **kwargs)


_session = requests.Session()
_session.mount('https://', _MimAdapter())


def get_rpls_and_rules():
    """Fetch the Assistant's RPLs and rules. Call once per run and pass the
    result to ask_mim for each row.
    Raises ValueError if MIM has no RPLs or no rules configured."""
    sources = (make_request('get', 'search-sources').json())
    rpls = list(filter(rpl_filter, sources))
    if not rpls:
        raise ValueError('There are no RPLs to search. '
                         'Configure an RPL and try again.')
    rules = (make_request('get', 'rules').json())
    if not rules:
        raise ValueError('There are no Assistant rules to run. '
                         'Configure an Assistant rule and try again.')
    return rpls, rules


def ask_mim(nid, rule_input, list_input, rpls, rules):
    """Launch an Assistant rule using the Web API.
    Run the rule named rule_input on the RPL named list_input,
    searching for series whose PatientID is nid.
    rpls and rules come from get_rpls_and_rules().
    """
    rule_id = select_rule(rules, rule_input)
    selected_rpl = select_source(rpls, list_input)
    tag = 'PatientID'
    operator = 'IS'

    data = get_run_body(rule_id, selected_rpl, tag, operator, nid)
    post_response = make_request('post', 'run', data)


def make_request(method, path, data=None):
    """
    Handle the api communications from MIM.
    :param method:
    :param url:
    :param data:
    :param headers:
    :return:
    """
    headers = {'Authorization': f"Bearer {os.environ.get('token')}"}
    server_address = os.environ.get('server', 'localhost')
    port = os.environ.get('port', '17443')
    api_path = f'https://{server_address}:{port}/mim/api/v1/assistant/'
    url = api_path + path

    if method == 'post':
        res = _session.post(url, json=data, headers=headers, verify=CA_CERT, timeout=30)
    if method == 'get':
        res = _session.get(url, json=data, headers=headers, verify=CA_CERT, timeout=30)
    if res.status_code != 200:
        # MIM usually returns JSON with a userFriendlyMessage, but auth failures
        # and proxy errors can return an empty or HTML body.
        try:
            detail = res.json()['userFriendlyMessage']
        except (ValueError, KeyError, TypeError):
            detail = res.text.strip()[:200] or res.reason
        raise Exception(f"HTTP {res.status_code}: {detail}")
    return res


def get_mim_config_path():
    """Get MIM's default configuration folder, depending on OS."""
    mim_config_path = ('C:/ProgramData/MIM/web_api/'
                       if sys.platform.startswith('win')
                       else '/Library/Application Support/MIM/web_api/')
    return mim_config_path


def rpl_filter(source):
    """Determine whether a source has a type of "RPL" or not."""
    source_type = source.get('type', 'other')
    if source_type.casefold() == 'RPL'.casefold():
        return True
    else:
        return False


def select_rule(rules, rule_input):
    """Return the rule ID of the rule named rule_input.
    Raises ValueError if no rule has that name."""
    for rule in rules:
        if rule['ruleName'] == rule_input:
            return rule['ruleId']
    raise ValueError(f"Assistant rule '{rule_input}' not found")


def select_source(sources, list_input):
    """Return the source (RPL) named list_input.
    Raises ValueError if no source has that name."""
    for source in sources:
        if source['patientListName'] == list_input:
            return source
    raise ValueError(f"Source list '{list_input}' not found")


def get_run_body(rule_id, rpl, tag, operator, value):
    """Generate the body of the HTTPS POST "run" endpoint."""
    return {
        'parameters': {
            'initialSeries': {
                'seriesFilter': {
                    '@type': 'SeriesFilterGroup',
                    'condition': 'OR',
                    'filters': [
                        {
                            '@type': 'SeriesFilter',
                            'tag': tag,
                            'operator': operator,
                            'value': value
                        }
                    ]
                },
                'dataLocationIdentifier': rpl
            }
        },
        'ruleId': rule_id
    }

