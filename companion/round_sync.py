"""Offline adapter for a normalized, completed golf round (not a Garmin API client)."""
import argparse
import json
import math
from pathlib import Path


def snapshot(round_data):
    if not isinstance(round_data, dict):
        raise ValueError('Runde muss ein JSON-Objekt sein')
    holes = round_data.get('holes')
    if not isinstance(holes, list) or len(holes) not in (9, 18):
        raise ValueError('Eine abgeschlossene Runde muss 9 oder 18 Löcher haben')
    seen = set()
    score = par_total = putts_total = known_putts = 0
    fairways, greens = [], []
    for hole in holes:
        if not isinstance(hole, dict):
            raise ValueError('Loch muss ein Objekt sein')
        n, par, strokes, putts = (hole.get(k) for k in ('hole', 'par', 'strokes', 'putts'))
        if type(n) is not int or not 1 <= n <= 18 or n in seen:
            raise ValueError('Ungültige oder doppelte Lochnummer')
        seen.add(n)
        if type(par) is not int or not 3 <= par <= 7 or type(strokes) is not int or not 1 <= strokes <= 99:
            raise ValueError(f'Loch {n}: Par oder Schlagzahl ungültig')
        score += strokes
        par_total += par
        fairway, green = hole.get('fairwayHit'), hole.get('greenInRegulation')
        if any(x is not None and type(x) is not bool for x in (fairway, green)):
            raise ValueError(f'Loch {n}: FIR/GIR muss true oder false sein')
        if par > 3 and fairway is not None:
            fairways.append(fairway)
        if putts is not None:
            if type(putts) is not int or not 0 <= putts < strokes:
                raise ValueError(f'Loch {n}: Putt-Zahl ungültig')
            putts_total += putts
            known_putts += 1
            if green is None:
                green = strokes - putts <= par - 2
        if green is not None:
            greens.append(green)
        shots = hole.get('shots')
        if shots is not None and (not isinstance(shots, list) or any(not isinstance(s, dict) for s in shots)):
            raise ValueError(f'Loch {n}: shots muss eine Liste von Objekten sein')
    difference = score - par_total
    relation = f'{difference:+d}' if difference else 'E'
    storage = {'lastRound.score': str(score), 'lastRound.scoreRelation': relation}
    for key, values in [('fairways', fairways), ('gir', greens)]:
        if values:
            storage['lastRound.' + key] = f'{sum(values) / len(values):.0%}'
    if known_putts == len(holes):
        storage['lastRound.putts'] = str(putts_total)
        storage['lastRound.puttsAvg'] = round(putts_total / known_putts, 1)
    hcp = round_data.get('handicap')
    if hcp is not None:
        if type(hcp) not in (int, float) or not -20 <= hcp <= 54 or not math.isfinite(hcp):
            raise ValueError('Handicap ungültig')
        storage['lastRound.hcp'] = f'{hcp:.1f}'
    net = round_data.get('netScore')
    if net is not None:
        if type(net) is not int or not -999 <= net <= 9999:
            raise ValueError('Netto-Score ungültig')
        storage['lastRound.netScore'] = f'Netto {net}  Score: {relation}'
    return {'storage': storage, 'scorecard': round_data}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('input', type=Path)
    args = parser.parse_args()
    try:
        result = snapshot(json.loads(args.input.read_text(encoding='utf-8-sig')))
        print(json.dumps(result, ensure_ascii=True, indent=2, allow_nan=False))
    except (OSError, ValueError) as error:
        parser.exit(1, f'{error}\n')


if __name__ == '__main__':
    main()
