import unittest

import coach_sync


class CoachSyncTest(unittest.TestCase):
    def setUp(self):
        self.card = {'holePars': '444444444444444444', 'holes': [
            {'number': n, 'strokes': 4, 'putts': 2} for n in range(10, 19)
        ]}
        self.card['holes'][0].update(strokes=5, fairwayShotOutcome='HIT')
        self.detail = {'scorecardDetails': [{'scorecard': self.card}]}
        self.shots = {'holeShots': [{'holeNumber': 10, 'shots': [
            {'meters': 180, 'startLoc': {'lat': 481000000, 'lon': 111000000},
             'endLoc': {'lat': 482000000, 'lon': 112000000}}
        ]}]}

    def test_coach_data_becomes_watch_snapshot(self):
        result = coach_sync.convert(self.detail, self.shots)
        self.assertEqual(result['storage']['lastRound.score'], '37')
        self.assertEqual(result['storage']['lastRound.scoreRelation'], '+1')
        self.assertEqual(result['storage']['lastRound.putts'], '18')
        self.assertEqual(result['storage']['lastRound.fairways'], '100%')
        self.assertNotIn('holeShots', result['storage'])
        shot = result['scorecard']['holes'][0]['shots'][0]
        self.assertEqual(shot['startLoc'], {'latitude': 48.1, 'longitude': 11.1})
        self.assertEqual(shot['endLoc'], {'latitude': 48.2, 'longitude': 11.2})

    def test_missing_putts_stay_unknown(self):
        del self.card['holes'][0]['putts']
        self.assertNotIn('lastRound.putts', coach_sync.convert(self.detail)['storage'])

    def test_unplayed_holes_are_rejected_instead_of_zero(self):
        self.card['holes'][0]['strokes'] = 0
        with self.assertRaisesRegex(ValueError, 'Schlagzahl'):
            coach_sync.convert(self.detail)

    def test_unknown_fairway_code_does_not_count_as_miss(self):
        self.card['holes'][0]['fairwayShotOutcome'] = 'UNKNOWN'
        self.assertNotIn('lastRound.fairways', coach_sync.convert(self.detail)['storage'])

    def test_wrong_shot_payload_is_not_silently_accepted(self):
        with self.assertRaisesRegex(ValueError, 'holeShots'):
            coach_sync.convert(self.detail, {'error': 'not a shot response'})

    def test_live_bridge_requests_one_scorecard_and_all_its_holes(self):
        calls = []

        class Client:
            def get_golf_scorecard(_, card_id):
                calls.append(('scorecard', card_id))
                return self.detail

            def get_golf_shot_data(_, card_id):
                calls.append(('all shots', card_id))
                return self.shots

        result = coach_sync.fetch(Client(), 123, include_shots=True)
        self.assertEqual(calls, [('scorecard', 123), ('all shots', 123)])
        self.assertEqual(result['storage']['lastRound.score'], '37')
