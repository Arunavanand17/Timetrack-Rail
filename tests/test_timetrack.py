import os
import tempfile
import unittest
from timetrack import create_app
from timetrack.services.security import reset_rate_limits


class TimeTrackRailTestCase(unittest.TestCase):
    def setUp(self):
        reset_rate_limits()
        self.db_fd, self.db_path = tempfile.mkstemp(suffix='.db')
        os.close(self.db_fd)
        self.app = create_app({
            'TESTING': True,
            'DATABASE_PATH': self.db_path,
            'SECRET_KEY': 'test-secret-key-for-unit-tests',
            'GEMINI_API_KEY': '',
            'RATE_LIMIT_ENABLED': True,
        })
        self.client = self.app.test_client()

    def tearDown(self):
        try:
            os.remove(self.db_path)
        except OSError:
            pass

    def _register(self, name='Alice', email='alice@example.com', password='password123'):
        return self.client.post('/api/auth/register', json={
            'name': name, 'email': email, 'password': password
        })

    def test_health_and_static_shell(self):
        r = self.client.get('/')
        self.assertEqual(r.status_code, 200)
        self.assertIn(b'RailGram', r.data)
        self.assertEqual(r.headers.get('X-Content-Type-Options'), 'nosniff')
        self.assertEqual(r.headers.get('X-Frame-Options'), 'DENY')

        h = self.client.get('/api/health')
        self.assertEqual(h.status_code, 200)
        hd = h.get_json()
        self.assertEqual(hd['status'], 'running')
        self.assertEqual(hd['project'], 'RailGram')
        self.assertEqual(hd['ai_mode'], 'rule-based-fallback')

        p = self.client.get('/api/providers/status')
        self.assertEqual(p.status_code, 200)
        self.assertIn('schedule_provider', p.get_json()['providers'])

    def test_auth_lifecycle_and_security(self):
        r = self._register()
        self.assertEqual(r.status_code, 201)
        self.assertIn('HttpOnly', r.headers.get('Set-Cookie', ''))

        # Duplicate email rejected
        r_dup = self._register()
        self.assertEqual(r_dup.status_code, 409)

        # Profile edit & preferences
        r_prof = self.client.patch('/api/auth/profile', json={'name': 'Alice Rail'})
        self.assertEqual(r_prof.status_code, 200)
        self.assertEqual(r_prof.get_json()['user']['name'], 'Alice Rail')

        r_pref = self.client.patch('/api/auth/preferences', json={
            'default_persona': 'exam', 'default_buffer_mins': 45,
            'home_station': 'Pune Jn (PUNE)', 'theme': 'dark', 'notifications_enabled': True
        })
        self.assertEqual(r_pref.status_code, 200)
        self.assertEqual(r_pref.get_json()['user']['default_persona'], 'exam')

        # Password change & re-login
        r_pw = self.client.post('/api/auth/change-password', json={
            'current_password': 'password123', 'new_password': 'newpassword456'
        })
        self.assertEqual(r_pw.status_code, 200)
        self.client.post('/api/auth/logout')

        self.assertEqual(self.client.post('/api/auth/login', json={'email': 'alice@example.com', 'password': 'password123'}).status_code, 401)
        self.assertEqual(self.client.post('/api/auth/login', json={'email': 'alice@example.com', 'password': 'newpassword456'}).status_code, 200)

    def test_deadline_search_core_and_personas(self):
        r = self.client.post('/api/trains/search', json={
            'source': 'Pune Jn (PUNE)', 'destination': 'Mumbai CSMT (CSMT)',
            'journey_date': '2026-12-22', 'deadline': '12:00',
            'venue_travel_minutes': 45, 'persona': 'standard'
        })
        self.assertEqual(r.status_code, 200)
        d = r.get_json()
        self.assertEqual(len(d['trains']), 2)
        self.assertEqual(d['rejected_count'], 2)
        self.assertEqual(d['trains'][0]['train_number'], '11010')
        self.assertEqual(d['trains'][0]['spare_minutes'], 80)
        self.assertEqual(d['trains'][0]['risk_tag'], 'Safe')
        self.assertEqual(d['trains'][1]['train_number'], '12124')
        self.assertEqual(d['trains'][1]['spare_minutes'], 50)
        self.assertEqual(d['trains'][1]['risk_tag'], 'Tight')

        # Exam persona adds +30m -> 11010 drops to 50m (Tight), 12124 drops to 20m (Risky)
        r2 = self.client.post('/api/trains/search', json={
            'source': 'PUNE', 'destination': 'CSMT',
            'journey_date': '2026-12-22', 'deadline': '12:00',
            'venue_travel_minutes': 45, 'persona': 'exam'
        })
        d2 = r2.get_json()
        self.assertEqual(d2['total_transit_minutes'], 75)
        self.assertEqual(d2['trains'][0]['spare_minutes'], 50)
        self.assertEqual(d2['trains'][0]['risk_tag'], 'Tight')
        self.assertEqual(d2['trains'][1]['spare_minutes'], 20)
        self.assertEqual(d2['trains'][1]['risk_tag'], 'Risky')

        # Flight persona adds +60m -> only 11010 qualifies with 20m (Risky)
        r3 = self.client.post('/api/trains/search', json={
            'source': 'PUNE', 'destination': 'CSMT',
            'journey_date': '2026-12-22', 'deadline': '12:00',
            'venue_travel_minutes': 45, 'persona': 'flight'
        })
        d3 = r3.get_json()
        self.assertEqual(len(d3['trains']), 1)
        self.assertEqual(d3['trains'][0]['spare_minutes'], 20)

    def test_strict_station_matching_no_false_positive(self):
        # Previously 'AT' falsely matched 'Karjat (KJT)'!
        r = self.client.post('/api/trains/search', json={
            'source': 'AT', 'destination': 'CSMT',
            'journey_date': '2026-12-22', 'deadline': '23:59',
            'venue_travel_minutes': 0
        })
        self.assertEqual(r.status_code, 200)
        self.assertEqual(len(r.get_json()['trains']), 0)

        # Valid intermediate segment: Vadodara (BRC) -> Mumbai Central (MMCT)
        r_ok = self.client.post('/api/trains/search', json={
            'source': 'BRC', 'destination': 'MMCT',
            'journey_date': '2026-12-22', 'deadline': '23:00',
            'venue_travel_minutes': 15
        })
        self.assertGreaterEqual(len(r_ok.get_json()['trains']), 1)

    def test_overnight_dates_and_weekday_validation(self):
        # 12309 PNBE -> NDLS arrives 07:40 on 2026-12-22, departs 19:35 on 2026-12-21
        r = self.client.post('/api/trains/search', json={
            'source': 'PNBE', 'destination': 'NDLS',
            'journey_date': '2026-12-22', 'deadline': '09:00',
            'venue_travel_minutes': 45
        })
        d = r.get_json()
        self.assertGreaterEqual(len(d['trains']), 1)
        t = d['trains'][0]
        self.assertTrue(t['is_overnight'])
        self.assertEqual(t['dep_date'], '2026-12-21')
        self.assertEqual(t['arr_date'], '2026-12-22')

        # 22436 Vande Bharat (NDLS->CNB) does NOT run on Thursdays (2026-12-24 is Thursday)
        r_thu = self.client.post('/api/trains/search', json={
            'source': 'NDLS', 'destination': 'CNB',
            'journey_date': '2026-12-24', 'deadline': '12:00',
            'venue_travel_minutes': 30
        })
        dt = r_thu.get_json()
        self.assertEqual([x['train_number'] for x in dt['trains']], ['12004'])
        self.assertEqual(dt['skipped_day_count'], 1)

    def test_validation_errors(self):
        self.assertEqual(self.client.post('/api/trains/search', json={
            'source': 'PUNE', 'destination': 'PUNE',
            'journey_date': '2026-12-22', 'deadline': '12:00', 'venue_travel_minutes': 30
        }).status_code, 400)
        self.assertEqual(self.client.post('/api/trains/search', json={
            'source': 'PUNE', 'destination': 'CSMT',
            'journey_date': 'bad-date', 'deadline': '12:00', 'venue_travel_minutes': 30
        }).status_code, 400)
        self.assertEqual(self.client.get('/api/pnr/123').status_code, 400)
        self.assertEqual(self.client.post('/api/assistant', json={'message': ''}).status_code, 400)

    def test_smart_search_and_delay_matrix(self):
        r = self.client.post('/api/trains/smart-search', json={
            'source': 'PUNE', 'destination': 'CSMT',
            'journey_date': '2026-12-22', 'train_type': 'Superfast', 'sort_by': 'duration'
        })
        self.assertEqual(r.status_code, 200)
        trains = r.get_json()['trains']
        self.assertEqual(len(trains), 2)
        self.assertLessEqual(trains[0]['ride_minutes'], trains[1]['ride_minutes'])

        dm = self.client.post('/api/delay/analyze', json={
            'source': 'PUNE', 'destination': 'CSMT',
            'journey_date': '2026-12-22', 'deadline': '12:00', 'venue_travel_minutes': 45
        })
        self.assertEqual(dm.status_code, 200)
        self.assertEqual(dm.get_json()['data_status'], 'simulated')
        self.assertEqual(dm.get_json()['trains'][0]['max_tolerable_delay_mins'], 80)

    def test_live_pnr_stations_and_ai(self):
        live = self.client.get('/api/trains/live?train_number=12124').get_json()
        self.assertEqual(live['data_status'], 'scheduled')
        self.assertFalse(live['is_live'])

        live_miss = self.client.get('/api/trains/live?train_number=99999').get_json()
        self.assertEqual(live_miss['data_status'], 'unavailable')

        pnr_demo = self.client.get('/api/pnr/1234567890').get_json()
        self.assertEqual(pnr_demo['mode'], 'demo')
        self.assertIsNotNone(pnr_demo['sample'])

        pnr_unavail = self.client.get('/api/pnr/1111111111').get_json()
        self.assertEqual(pnr_unavail['mode'], 'unavailable')
        self.assertIsNone(pnr_unavail['sample'])

        st = self.client.get('/api/stations/NDLS')
        self.assertEqual(st.status_code, 200)
        self.assertGreater(len(st.get_json()['trains']), 0)

        ai = self.client.post('/api/assistant', json={
            'message': 'What buffer for exam?',
            'context': {'source': 'PUNE', 'destination': 'CSMT', 'deadline': '12:00'}
        })
        self.assertEqual(ai.status_code, 200)
        self.assertIn('PUNE', ai.get_json()['reply'])

    def test_user_isolation_journeys_budget_groups_and_pii(self):
        # User A creates journey, search, booking, expense, group
        self._register('Alice', 'alice@example.com')
        self.client.post('/api/trains/search', json={
            'source': 'PUNE', 'destination': 'CSMT',
            'journey_date': '2026-12-22', 'deadline': '12:00', 'venue_travel_minutes': 45
        })
        j_id = self.client.post('/api/journeys', json={
            'source': 'PUNE', 'destination': 'CSMT', 'journey_date': '2026-12-22', 'train_number': '11010'
        }).get_json()['journey']['id']
        exp_id = self.client.post('/api/expenses', json={
            'category': 'Train Fare', 'label': 'Ticket', 'amount': 450, 'entry_type': 'estimated'
        }).get_json()['expense']['id']
        self.client.post('/api/expenses', json={
            'category': 'Food', 'label': 'Lunch', 'amount': 200, 'entry_type': 'actual'
        })
        bud = self.client.get('/api/expenses').get_json()['summary']
        self.assertEqual(bud['estimated_total'], 450)
        self.assertEqual(bud['actual_total'], 200)
        self.assertEqual(bud['remaining_budget'], 250)

        grp = self.client.post('/api/groups', json={
            'title': 'Exam Trip', 'source': 'KOTA', 'destination': 'NDLS', 'journey_date': '2026-12-25'
        }).get_json()
        invite = grp['invite_code']

        # PII blocker in community
        r_pii = self.client.post('/api/community/posts', json={
            'category': 'Travel Tip', 'title': 'Check my ticket please',
            'body': 'My PNR is 1234567890 and phone is 9876543210 email test@example.com'
        })
        self.assertEqual(r_pii.status_code, 400)

        r_clean = self.client.post('/api/community/posts', json={
            'category': 'Travel Tip', 'station_or_route': 'NDLS',
            'title': 'Ajmeri Gate exit tip', 'body': 'Use Ajmeri Gate exit if you are booking app cabs or Airport Metro.'
        })
        self.assertEqual(r_clean.status_code, 201)

        # Missing search delete returns 404
        self.assertEqual(self.client.delete('/api/searches/99999').status_code, 404)

        # User B logs in -> cannot mutate User A's journey or expense, CAN join group
        self.client.post('/api/auth/logout')
        self._register('Bob', 'bob@example.com')
        self.assertEqual(self.client.delete(f'/api/journeys/{j_id}').status_code, 404)
        self.assertEqual(self.client.delete(f'/api/expenses/{exp_id}').status_code, 404)
        self.assertEqual(self.client.post('/api/groups/join', json={'invite_code': invite}).status_code, 200)
        self.assertEqual(self.client.post('/api/groups/join', json={'invite_code': invite}).status_code, 409)
        self.assertEqual(self.client.delete(f"/api/groups/{grp['group_id']}").status_code, 404)

    def test_qa_regressions_pii_csrf_favicon_and_day2_origin(self):
        from datetime import date, time
        from timetrack.services.planner import run_deadline_search, run_smart_search
        from timetrack.services.security import detect_sensitive_pii

        # 1. Favicon returns 204 instead of full HTML SPA shell
        self.assertEqual(self.client.get('/favicon.ico').status_code, 204)

        # 2. Spaced & hyphenated PII blocked; dates/train numbers/helplines allowed
        self.assertTrue(detect_sensitive_pii('PNR 123-4567890'))
        self.assertTrue(detect_sensitive_pii('Call 9876 543 210'))
        self.assertTrue(detect_sensitive_pii('Call 987-654-3210'))
        self.assertTrue(detect_sensitive_pii('Ping +91 98765 43210'))
        self.assertFalse(detect_sensitive_pii('Train 11010 on 2026-12-22 helpline 139'))

        # 3. Cross-origin CSRF blocked on state-changing API requests
        self._register('CsrfUser', 'csrf@example.com')
        r_csrf = self.client.post(
            '/api/journeys',
            headers={'Origin': 'https://evil.example'},
            json={'source': 'PUNE', 'destination': 'CSMT', 'journey_date': '2026-12-22'}
        )
        self.assertEqual(r_csrf.status_code, 403)

        # 4. Day-2 intermediate stop checks ACTUAL origin departure weekday
        mock_overnight = [{
            'train_number': '99001', 'train_name': 'Overnight No-Tue', 'train_type': 'Express',
            'source_code': 'PNBE', 'source_name': 'Patna Jn', 'dest_code': 'NDLS', 'dest_name': 'New Delhi',
            'dep_time': '20:00', 'arr_time': '06:00', 'days': 'Mon,Wed,Thu,Fri,Sat,Sun',
            'distance_km': 1000, 'classes': ['3A'],
            'stops': [
                {'code': 'PNBE', 'station': 'Patna Jn (PNBE)', 'arr': 'Starts', 'dep': '20:00', 'day': 1},
                {'code': 'PRYJ', 'station': 'Prayagraj Jn (PRYJ)', 'arr': '01:00', 'dep': '01:05', 'day': 2},
                {'code': 'NDLS', 'station': 'New Delhi (NDLS)', 'arr': '06:00', 'dep': 'Ends', 'day': 2},
            ]
        }]
        # Wed 2026-12-23 01:05 at PRYJ originated Tue 2026-12-22 (not running!)
        self.assertEqual(len(run_deadline_search(mock_overnight, 'PRYJ', 'NDLS', date(2026, 12, 23), time(9, 0), 30)['trains']), 0)
        self.assertEqual(len(run_smart_search(mock_overnight, 'PRYJ', 'NDLS', date(2026, 12, 23))['trains']), 0)
        # Thu 2026-12-24 01:05 at PRYJ originated Wed 2026-12-23 (running!)
        self.assertEqual(len(run_deadline_search(mock_overnight, 'PRYJ', 'NDLS', date(2026, 12, 24), time(9, 0), 30)['trains']), 1)

    def test_phase9_community_security_voting_reports_and_ratelimit(self):
        # 1. Create a post as Alice
        self._register('Alice', 'alice9@example.com')
        post = self.client.post('/api/community/posts', json={
            'category': 'Travel Tip', 'station_or_route': 'CSMT',
            'title': 'Peak hour exit tip', 'body': 'Allow 15 extra minutes during morning peak hours at CSMT.'
        }).get_json()['post']
        pid = post['id']

        # Owner cannot report own post (400)
        self.assertEqual(
            self.client.post(f'/api/community/posts/{pid}/report', json={'reason': 'Spam'}).status_code, 400
        )

        # Invalid category filter rejected (400)
        self.assertEqual(self.client.get('/api/community/posts?category=InvalidCat').status_code, 400)

        # 2. Unauthenticated vote & report MUST return 401
        self.client.post('/api/auth/logout')
        self.assertEqual(self.client.post(f'/api/community/posts/{pid}/helpful').status_code, 401)
        self.assertEqual(
            self.client.post(f'/api/community/posts/{pid}/report', json={'reason': 'Spam'}).status_code, 401
        )
        self.assertEqual(self.client.delete(f'/api/community/posts/{pid}').status_code, 401)

        # 3. Bob votes once (200), duplicate vote blocked (409), count stays 1
        self._register('Bob', 'bob9@example.com')
        v1 = self.client.post(f'/api/community/posts/{pid}/helpful')
        self.assertEqual(v1.status_code, 200)
        self.assertEqual(v1.get_json()['helpful_count'], 1)
        v2 = self.client.post(f'/api/community/posts/{pid}/helpful')
        self.assertEqual(v2.status_code, 409)
        self.assertEqual(v2.get_json()['helpful_count'], 1)

        # Bob cannot delete Alice's post (404)
        self.assertEqual(self.client.delete(f'/api/community/posts/{pid}').status_code, 404)

        # Invalid report reason rejected (400)
        self.assertEqual(
            self.client.post(f'/api/community/posts/{pid}/report', json={'reason': 'Because I said so'}).status_code, 400
        )
        # Valid report succeeds (200), duplicate blocked (409)
        self.assertEqual(
            self.client.post(f'/api/community/posts/{pid}/report', json={'reason': 'Spam', 'details': 'test'}).status_code, 200
        )
        self.assertEqual(
            self.client.post(f'/api/community/posts/{pid}/report', json={'reason': 'Spam'}).status_code, 409
        )

        # 4 more unique users reporting auto-hides the post (threshold = 5)
        for idx in range(2, 6):
            self.client.post('/api/auth/logout')
            self._register(f'User{idx}', f'u{idx}@example.com')
            r_rep = self.client.post(f'/api/community/posts/{pid}/report', json={'reason': 'Inaccurate Information'})
            self.assertEqual(r_rep.status_code, 200)
        visible_ids = [p['id'] for p in self.client.get('/api/community/posts').get_json()['posts']]
        self.assertNotIn(pid, visible_ids)

    def test_phase9_rate_limit_header_sqli_and_fk_cascade(self):
        from timetrack.db import get_db

        # Rate limiter returns 429 with Retry-After header
        hit_429 = None
        for _ in range(25):
            r = self.client.post('/api/auth/login', json={'email': 'nobody@example.com', 'password': 'wrongpassword'})
            if r.status_code == 429:
                hit_429 = r
                break
        self.assertIsNotNone(hit_429)
        self.assertIn('Retry-After', hit_429.headers)

        # SQL injection resistance across query params
        self.assertEqual(self.client.get("/api/stations?q=' OR '1'='1").get_json()['count'], 0)
        self.assertEqual(self.client.get("/api/trains/live?train_number=' OR 1=1 --").get_json()['mode'], 'unavailable')

        # Foreign-key cascade works on delete
        reset_rate_limits()
        self._register('FkUser', 'fk@example.com')
        with self.app.app_context():
            with get_db() as db:
                uid = db.execute('SELECT id FROM users WHERE email=?', ('fk@example.com',)).fetchone()['id']
                db.execute(
                    'INSERT INTO saved_journeys (user_id, title, source, destination, journey_date) VALUES (?, ?, ?, ?, ?)',
                    (uid, 'Cascade', 'PUNE', 'CSMT', '2026-12-22')
                )
                db.execute('DELETE FROM users WHERE id=?', (uid,))
                rem = db.execute('SELECT COUNT(*) AS c FROM saved_journeys WHERE user_id=?', (uid,)).fetchone()['c']
                self.assertEqual(rem, 0)

    def test_phase10_concurrent_memory_and_atomic_redis_lua_contract(self):
        import concurrent.futures
        from timetrack.services.security import ATOMIC_RATE_LIMIT_LUA, _check_memory_limit, _check_redis_limit

        # 1. Thread-safe concurrent enforcement on memory sliding window
        reset_rate_limits()
        def hit(_):
            return _check_memory_limit(('conc', '10.0.0.1'), max_requests=5, window_seconds=60)[0]

        with concurrent.futures.ThreadPoolExecutor(max_workers=12) as pool:
            results = list(pool.map(hit, range(25)))
        self.assertEqual(results.count(True), 5)
        self.assertEqual(results.count(False), 20)

        # 2. Verify Lua script enforces atomic ZREMRANGEBYSCORE/ZCARD/conditional ZADD & Retry-After
        self.assertIn('ZREMRANGEBYSCORE', ATOMIC_RATE_LIMIT_LUA)
        self.assertIn('ZCARD', ATOMIC_RATE_LIMIT_LUA)
        self.assertIn('PEXPIRE', ATOMIC_RATE_LIMIT_LUA)
        self.assertIn('ZRANGE', ATOMIC_RATE_LIMIT_LUA)

        # Simulated script callable verifying unique member IDs and Retry-After propagation
        seen_members = set()
        store = []
        def fake_lua(keys, args):
            now_ms, window_ms, max_req, member = int(args[0]), int(args[1]), int(args[2]), args[3]
            seen_members.add(member)
            store[:] = [ts for ts in store if ts > now_ms - window_ms]
            if len(store) >= max_req:
                retry_ms = max(1000, window_ms - (now_ms - store[0]))
                return [0, (retry_ms + 999) // 1000]
            store.append(now_ms)
            return [1, 0]

        self.assertEqual(_check_redis_limit(fake_lua, 'k', 2, 10), (True, 0))
        self.assertEqual(_check_redis_limit(fake_lua, 'k', 2, 10), (True, 0))
        allowed, retry_after = _check_redis_limit(fake_lua, 'k', 2, 10)
        self.assertFalse(allowed)
        self.assertGreaterEqual(retry_after, 1)
        self.assertLessEqual(retry_after, 10)
        self.assertEqual(len(seen_members), 3)  # all unique UUID members

    def test_phase10_all_13_modules_smoke(self):
        # Verify key read endpoints across modules respond cleanly
        for path in ('/', '/api/health', '/api/providers/status', '/api/personas', '/api/stations',
                     '/api/trains', '/api/trains/corridors', '/api/trains/live?train_number=12124',
                     '/api/pnr/1234567890', '/api/community/posts'):
            self.assertEqual(self.client.get(path).status_code, 200, path)


if __name__ == '__main__':
    unittest.main(verbosity=2)
