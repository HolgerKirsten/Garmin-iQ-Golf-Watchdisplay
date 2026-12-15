"""Bridge from Garmin Activity KI Coach's Golf data format to a watch snapshot."""
import argparse
import getpass
import json
import sys
from pathlib import Path

from round_sync import snapshot


def _rows(payload, key):
    rows = payload.get(key) if isinstance(payload, dict) else None
    if not isinstance(rows, list) or any(not isinstance(row, dict) for row in rows):
        raise ValueError(f'Unerwartetes Garmin-Format: {key}')
    return rows


def _shot(raw):
    shot = {}
    distance = raw.get('meters')
    if type(distance) in (int, float) and 0 < distance < float('inf'):
        shot['distanceMeters'] = distance
    for key in ('startLoc', 'endLoc'):
        location = raw.get(key)
        if not isinstance(location, dict):
            continue
        coords = {}
        for axis, label, limit in (('lat', 'latitude', 90), ('lon', 'longitude', 180)):
            value = location.get(axis)
            if type(value) is int and -limit * 10**7 <= value <= limit * 10**7:
                coords[label] = value / 10**7
        if coords:
            shot[key] = coords
    return shot


def _pars(card):
    courses = card.get('courseSnapshots')
    course = courses[0] if isinstance(courses, list) and courses else None
    for record in (card, course):
        value = record.get('holePars') if isinstance(record, dict) else None
        if isinstance(value, str):
            value = list(value)
        if isinstance(value, list) and len(value) in (9, 18):
            return [int(x) if str(x) in ('3', '4', '5', '6', '7') else None for x in value]
    return []


def convert(detail, shots=None):
    details = _rows(detail, 'scorecardDetails')
    card = details[0].get('scorecard') if len(details) == 1 else None
    if not isinstance(card, dict):
        raise ValueError('Garmin hat nicht genau eine Scorecard geliefert')
    holes = _rows(card, 'holes')
    pars = _pars(card)
    shots_by_hole = {}
    if shots is not None:
        for group in _rows(shots, 'holeShots'):
            n = group.get('holeNumber')
            if type(n) is not int or not 1 <= n <= 18 or n in shots_by_hole:
                raise ValueError('Ungültige oder doppelte Lochnummer in holeShots')
            shots_by_hole[n] = [_shot(shot) for shot in _rows(group, 'shots')]
    normalized = []
    for index, hole in enumerate(holes):
        n = hole.get('number')
        if type(n) is not int or not 1 <= n <= 18:
            raise ValueError('Ungültige Lochnummer in Scorecard')
        par = hole.get('par')
        if par is None and len(pars) == 18:
            par = pars[n - 1]
        elif par is None and len(holes) == len(pars) == 9:
            par = pars[index]
        row = {'hole': n, 'par': par, 'strokes': hole.get('strokes'), 'putts': hole.get('putts')}
        outcome = hole.get('fairwayShotOutcome')
        if outcome == 'HIT':
            row['fairwayHit'] = True
        elif outcome in ('MISS', 'LEFT', 'RIGHT', 'SHORT', 'LONG'):
            row['fairwayHit'] = False
        if n in shots_by_hole:
            row['shots'] = shots_by_hole[n]
        normalized.append(row)
    return snapshot({'holes': normalized})


def fetch(client, card_id, *, include_shots=False):
    detail = client.get_golf_scorecard(card_id)
    result = convert(detail)
    return convert(detail, client.get_golf_shot_data(card_id)) if include_shots else result


def _live(args):
    try:
        from garminconnect import Garmin
    except ImportError:
        raise ValueError('Live-Modus braucht garminconnect; siehe companion/README.md') from None
    if args.login and not sys.stdin.isatty():
        raise ValueError('Anmeldung nur im interaktiven PC-/NUK-Terminal starten')
    try:
        if args.login:
            email = getpass.getpass('Garmin-Konto-E-Mail: ')
            client = Garmin(email, getpass.getpass('Garmin-Passwort: '),
                            prompt_mfa=lambda: getpass.getpass('Garmin-MFA-Code: '))
        else:
            client = Garmin()
        client.login(str(args.tokenstore))
    except Exception as error:
        raise ValueError(f'Garmin-Anmeldung fehlgeschlagen ({type(error).__name__})') from None
    try:
        if args.list:
            data = client.get_golf_summary(limit=10)
            rows = _rows({'scorecardSummaries': data} if isinstance(data, list) else data, 'scorecardSummaries')
            return [{key: row[key] for key in ('id', 'startTime', 'strokes') if key in row} for row in rows]
        return fetch(client, args.card, include_shots=args.include_shots)
    except Exception as error:
        status = getattr(getattr(error, 'response', None), 'status_code', None)
        reason = f'HTTP {status}' if type(status) is int else type(error).__name__
        if type(error) is ValueError:
            reason += f': {error}'
        raise ValueError(f'Garmin-Golf-Abruf fehlgeschlagen ({reason})') from None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='mode', required=True)
    offline = commands.add_parser('files', help='lokal gespeicherte Coach-Rohdaten konvertieren')
    offline.add_argument('detail', type=Path)
    offline.add_argument('--shots', type=Path)
    live = commands.add_parser('live', help='Scorecard direkt mit garminconnect abrufen')
    target = live.add_mutually_exclusive_group(required=True)
    target.add_argument('--card', type=int)
    target.add_argument('--list', action='store_true')
    live.add_argument('--include-shots', action='store_true')
    live.add_argument('--tokenstore', type=Path, default=Path.home() / '.garminconnect')
    live.add_argument('--login', action='store_true', help='Garmin-Anmeldung im lokalen Terminal')
    args = parser.parse_args()
    if args.mode == 'live' and (args.card is not None and args.card <= 0 or args.list and args.include_shots):
        parser.error('--card muss positiv sein; --include-shots benötigt --card')
    try:
        if args.mode == 'files':
            detail = json.loads(args.detail.read_text(encoding='utf-8-sig'))
            shots = json.loads(args.shots.read_text(encoding='utf-8-sig')) if args.shots else None
            result = convert(detail, shots)
        else:
            result = _live(args)
        print(json.dumps(result, ensure_ascii=True, indent=2, allow_nan=False))
    except (OSError, ValueError) as error:
        parser.exit(1, f'{error}\n')


if __name__ == '__main__':
    main()
