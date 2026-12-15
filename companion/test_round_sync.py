import unittest

from round_sync import snapshot


def round_data():
    return {'handicap': 12.4, 'netScore': 36, 'holes': [
        {'hole': n, 'par': 3 if n == 1 else 4, 'strokes': 4,
         'putts': 2, 'fairwayHit': n % 2 == 0,
         'shots': [{'club': '7i', 'distanceM': 120}]} for n in range(1, 10)
    ]}


class SnapshotTest(unittest.TestCase):
    def test_round_produces_watch_values_and_keeps_tracked_shots(self):
        result = snapshot(round_data())
        self.assertEqual(result['storage'], {
            'lastRound.hcp': '12.4', 'lastRound.score': '36',
            'lastRound.scoreRelation': '+1', 'lastRound.fairways': '50%',
            'lastRound.gir': '89%', 'lastRound.putts': '18',
            'lastRound.puttsAvg': 2.0, 'lastRound.netScore': 'Netto 36  Score: +1',
        })
        self.assertEqual(result['scorecard']['holes'][0]['shots'][0]['distanceM'], 120)

    def test_missing_putts_are_not_zero_and_do_not_infer_gir_for_that_hole(self):
        data = round_data()
        del data['holes'][0]['putts']
        result = snapshot(data)['storage']
        self.assertNotIn('lastRound.putts', result)
        self.assertNotIn('lastRound.puttsAvg', result)
        self.assertEqual(result['lastRound.gir'], '100%')

    def test_duplicate_holes_are_rejected(self):
        data = round_data()
        data['holes'][1]['hole'] = 1
        with self.assertRaisesRegex(ValueError, 'Lochnummer'):
            snapshot(data)

    def test_incomplete_round_is_rejected(self):
        data = round_data()
        data['holes'].pop()
        with self.assertRaisesRegex(ValueError, '9 oder 18'):
            snapshot(data)
