"""Validate numbers and citations against tool evidence before showing a reply."""

import json
import re
from decimal import Decimal, InvalidOperation
from app.config import get_settings

NUMBER = re.compile(r'(?P<rupee>(?:₹|INR\s*|Rs\.?\s*)\s*)?(?P<number>\d[\d,]*(?:\.\d+)?)(?P<percent>\s*(?:%|percent\b|per\s+cent\b))?', re.I)
CITATION = re.compile(r'[\[【]\s*(?:SOURCE\s*)?(\d+)\s*[\]】]', re.I)
OWN_LABEL = 'your file'


def canonical_citations(text):
    return CITATION.sub(r'[\1]', text)


def _without_noise(text):
    """Drop what is not a quantity: citation marks, dates, list ordinals and table row counters."""
    text = CITATION.sub(' ', text)
    for pattern in get_settings().verify['date_patterns']:
        text = re.sub(pattern, ' ', text, flags=re.I)
    lines, count = [], 0
    for line in text.splitlines():
        line = re.sub(r'^\s*(?:[-*]\s*)?\d+[.)]\s', ' ', line)
        if line.lstrip().startswith('|'):
            cells = line.strip().strip('|').split('|')
            if cells and re.fullmatch(r'\s*\d+\s*', cells[0]) and int(cells[0]) == count + 1:
                count += 1
                line = '|' + '|'.join(cells[1:]) + '|'
        else:
            count = 0
        lines.append(line)
    return '\n'.join(lines)


def numbers(text, *, quantities=False):
    """(value, unit) pairs. With quantities=True years are skipped too (reply side)."""
    low, high = get_settings().verify['year_range']
    result = []
    for match in NUMBER.finditer(_without_noise(text)):
        try:
            value = Decimal(match['number'].replace(',', ''))
        except InvalidOperation:
            continue
        unit = 'rupee' if match['rupee'] else 'percent' if match['percent'] else None
        if quantities and unit is None and value == value.to_integral_value() and low <= value <= high and ',' not in match['number']:
            continue
        result.append((value, unit))
    return result


def _matches(value, unit, known, known_unit):
    close = abs(value - known) <= Decimal(str(get_settings().verify['tolerance_abs']))
    # Only a rupee amount against a percentage (or the reverse) is a contradiction; a bare number carries no unit to contradict.
    return close and (unit is None or known_unit is None or unit == known_unit)


def check(reply, results, cite=True):
    reply = canonical_citations(reply)
    evidence = json.dumps([value for _, value in results], ensure_ascii=False, default=str)
    allowed = numbers(evidence)
    for _, result in results:
        for key, value in result.get('data', {}).get('rate', {}).items():
            if key.endswith('_percent'):
                allowed.extend((number, 'percent') for number, _ in numbers(str(value)))
    bad = [(str(value), unit) for value, unit in numbers(reply, quantities=True) if not any(_matches(value, unit, known, known_unit) for known, known_unit in allowed)]
    items = [item for _, result in results for item in result.get('data', {}).get('items', []) if 'n' in item]
    sources = {str(item['n']) for item in items}
    citations = re.findall(r'\[(\d+)\]', reply)
    # The same rule for the customer's own file as for the bank's documents: a reply built from passages must cite them.
    # A summary is the exception (cite=False): code attaches the page references after the check, so the model is not asked to cite.
    needs_citation = cite and bool(items)
    missing = needs_citation and not citations and reply not in get_settings().messages['answers'].values()
    return not bad and not missing and all(citation in sources for citation in citations), {'numbers': bad, 'citations': [value for value in citations if value not in sources], 'missing_citation': missing}
