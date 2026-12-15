"""Interactive one-round Garmin Golf Community probe for this Android runtime."""
import getpass
import logging
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "companion"))

from coach_sync import fetch
from garminconnect import Garmin


def main():
    if not (sys.stdin.isatty() and sys.stderr.isatty()):
        print('Nur im eigenen interaktiven Handy-Terminal ausführen. Keine Zugangsdaten im Chat.', file=sys.stderr)
        return 2
    logging.disable(logging.CRITICAL)
    stage = 'Anmeldung'
    try:
        client = Garmin(getpass.getpass('Garmin-E-Mail: '), getpass.getpass('Garmin-Passwort: '),
                        prompt_mfa=lambda: getpass.getpass('Garmin-MFA-Code: '))
        os.environ.pop("GARMINTOKENS", None)
        client.login()
        print('Anmeldung erfolgreich.')
        stage = 'Scorecard-Liste'
        data = client.get_golf_summary(limit=10)
        rows = data.get('scorecardSummaries') if isinstance(data, dict) else data
        if not isinstance(rows, list):
            print('Scorecard-Liste: Antwortformat unbekannt.')
            return 1
        candidates = []
        for row in rows:
            if not isinstance(row, dict):
                continue
            value = str(row.get('id', ''))
            if value.isascii() and value.isdecimal() and len(value) <= 30 and int(value) > 0:
                candidates.append(int(value))
        if not candidates:
            print('Scorecard-Liste: keine Scorecard gefunden.')
            return 1
        for i, card_id in enumerate(candidates, 1):
            print(f'{i}. Scorecard {card_id}')
        choice = input('Nummer einer abgeschlossenen Runde: ').strip()
        if not choice.isascii() or not choice.isdecimal() or len(choice) > 3 or not 1 <= int(choice) <= len(candidates):
            print('Ungültige Auswahl.')
            return 2
        stage = 'Scorecard-Details'
        result = fetch(client, candidates[int(choice) - 1])
        for title, name in [('Schläge', 'score'), ('Zu Par', 'scoreRelation'), ('Putts', 'putts')]:
            print(f'{title}: {result["storage"].get("lastRound." + name, "nicht geliefert")}')
        return 0
    except Exception as error:
        item, status = error, None
        for _ in range(5):
            status = getattr(getattr(item, 'response', None), 'status_code', None)
            if type(status) is int:
                break
            item = getattr(item, '__cause__', None) or getattr(item, '__context__', None)
            if item is None:
                break
        reason = f'HTTP {status}' if type(status) is int else type(error).__name__
        print(f'{stage} fehlgeschlagen ({reason}).', file=sys.stderr)
        return 1


if __name__ == '__main__':
    sys.exit(main())
