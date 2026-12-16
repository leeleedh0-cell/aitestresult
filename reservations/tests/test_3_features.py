"""문제 3 픽업 예약 — 회귀 테스트(지킬 기능). 고치기 전후 모두 통과해야 한다.

정답은 업무 규칙(docs/rules-3.md)으로 정한 결과다. 데이터는 notes/keep-3.md 「정답 데이터셋」 그대로다.
화면의 결과 문구(flow.reserve)와 저장된 수(flow.saved_counts)로 확인한다.
지금 시각은 2026-12-01(화) 14:00 서울로 고정한다. 픽업 날짜는 화~토요일로 잡는다(월 · 일은 재현 테스트 C1).
"""

import re

from django.test import TestCase

from catalog.tests.factories import make_category, make_product
from reservations.models import DailyCapacity, Reservation
from reservations.tests.flow import at, frozen_now, make_pickup_store, product, reserve, saved_counts

NOW = "2026-12-01 14:00"  # 화요일
WALNUT = "walnut-campagne"  # 본점 하루 한도 12개
BUTTER = "butter-loaf"  # 한도를 따로 정하지 않은 상품(기본 20개)
DONE = re.compile(r"예약 완료: 확인 번호 P\d{5}")
MSG_HOURS = "픽업 시각은 08:00~19:30 사이여야 합니다."
MSG_LEAD = "픽업은 지금부터 2시간 뒤부터 예약할 수 있습니다."
MSG_DAYS = "픽업은 오늘부터 7일 이내로만 예약할 수 있습니다."
MSG_QTY = "한 번에 1~10개까지 예약할 수 있습니다."
MSG_INPUT = "입력을 확인해 주세요(매장, 상품, 수량, 날짜, 시각)."


def over_message(left):
    return f"선택한 날의 예약 가능 수량을 넘었습니다(남은 수량 {left}개)."


class PickupFeatureTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.store = make_pickup_store("본점", opens=8, closes=20, closed_weekday=0)  # 08:00~20:00, 월요일 휴무
        cls.gangnam = make_pickup_store("강남점", opens=9, closes=21, closed_weekday=6)
        bread = make_category("깜빠뉴 · 식빵", "bread", display_order=1)
        make_product("호두 깜빠뉴", bread, slug=WALNUT)
        make_product("버터 식빵", bread, slug=BUTTER)
        DailyCapacity.objects.create(store=cls.store, product=product(WALNUT), daily_limit=12)

    def assert_result(self, result, expected):
        """접수는 「예약 완료: 확인 번호 P00000」 꼴, 거절은 안내 문구 그대로인지 본다."""
        if expected == "DONE":
            self.assertTrue(DONE.fullmatch(result["message"]), f"결과 문구 「{result['message']}」")
        else:
            self.assertEqual(result["message"], expected)

    def add_prior(self, store, slug, pickup, quantity):
        Reservation.objects.create(store=store, product=product(slug), quantity=quantity,
                                   pickup_at=at(pickup), created_at=at(NOW))

    # 기능: 규칙을 모두 지킨 예약은 받고, 예약 1건과 매장 알림 1건을 저장한다 (OK) · F-PICKUP-001 · T-PICKUP-001-FUNC-001
    def test_ok_valid_reservation_saved_with_notification(self):
        for pickup_date, pickup_time, quantity in [("2026-12-02", "11:00", 2)]:  # Given: E1 수요일 11:00, 2개
            with self.subTest(pickup=f"{pickup_date} {pickup_time}", quantity=quantity):
                with frozen_now(NOW):
                    result = reserve(self.client, self.store, WALNUT, quantity, pickup_date, pickup_time)  # When
                # Then: 「예약 완료: 확인 번호 P00001」 꼴 · 예약 1건 · 알림 1건 (제약 2)
                self.assertEqual(result["status"], 200)
                self.assertEqual(result["message"], "예약 완료: 확인 번호 P00001")
                self.assertEqual(saved_counts(), {"reservations": 1, "notifications": 1})

    # 기능: 규칙을 모두 지킨 예약은 받고, 예약 1건과 매장 알림 1건을 저장한다 (OK) · F-PICKUP-001 · T-PICKUP-001-FUNC-002
    def test_ok_invalid_input_shows_check_message_and_saves_nothing(self):
        # Given: 잘못된 입력 세 가지(수량이 숫자가 아님 · 없는 날짜 · 없는 상품)
        for slug, quantity, pickup_date in [(WALNUT, "abc", "2026-12-02"), (WALNUT, 2, "2026-13-01"), ("no-such-bread", 2, "2026-12-02")]:
            with self.subTest(slug=slug, quantity=quantity, pickup_date=pickup_date):
                with frozen_now(NOW):
                    result = reserve(self.client, self.store, slug, quantity, pickup_date, "11:00")  # When
                # Then: 입력 확인 안내 · 응답 400 · 저장 0건
                self.assertEqual(result["status"], 400)
                self.assertEqual(result["message"], MSG_INPUT)
                self.assertEqual(saved_counts(), {"reservations": 0, "notifications": 0})

    # 기능: 규칙을 모두 지킨 예약은 받고, 예약 1건과 매장 알림 1건을 저장한다 (OK) · F-PICKUP-001 · T-PICKUP-001-FUNC-003
    def test_ok_status_table_shows_daily_total_and_limit(self):
        # Given: 12-03(목) 08:00(UTC로는 전날) 10개 + 15:00 5개가 이미 있다(한도 12)
        self.add_prior(self.store, WALNUT, "2026-12-03 08:00", 10)
        self.add_prior(self.store, WALNUT, "2026-12-03 15:00", 5)
        # When: 12-02(수) 11:00에 2개를 예약하고 예약 화면 아래 「예약 현황」 표를 읽는다
        with frozen_now(NOW):
            result = reserve(self.client, self.store, WALNUT, 2, "2026-12-02", "11:00")
            html = self.client.get("/reservations/new/").content.decode("utf-8")
        self.assertTrue(DONE.fullmatch(result["message"]), f"결과 문구 「{result['message']}」")
        table = html.split('id="reservation-status"', 1)[1].split("</table>", 1)[0]
        rows = [
            {col: " ".join(text.split()) for col, text in re.findall(r'data-col="(\w+)"[^>]*>(.*?)</td>', row, re.S)}
            for row in re.findall(r"<tr>(.*?)</tr>", table, re.S)
        ]
        rows = [{key: re.sub(r"<[^>]+>", "", value) for key, value in row.items()} for row in rows if row]
        # Then: 서울 날짜 · 매장 · 상품별 합계와 한도, 넘으면 「한도 초과」
        expected = [
            ("12-02(수)", "2개", "12개", "정상"),
            ("12-03(목)", "15개", "12개", "한도 초과"),
        ]
        for date_label, total, limit, state in expected:
            with self.subTest(date=date_label):
                row = next((r for r in rows if r["date"] == date_label), None)
                self.assertIsNotNone(row, f"예약 현황 표에 {date_label} 줄이 없다: {rows}")
                self.assertEqual(row["store"], "본점 (08:00~20:00, 월요일 휴무)")
                self.assertEqual(row["product"], "호두 깜빠뉴")
                self.assertEqual((row["total"], row["limit"], row["state"]), (total, limit, state))
        self.assertEqual(len(rows), 2, f"표의 줄: {rows}")

    # 기능: 픽업 예약 화면이 열린다(메뉴 「픽업 예약」에서) (OK) · F-COMMON-002 · T-COMMON-002-FUNC-001
    def test_ok_reservation_page_opens_from_menu(self):
        # Given: 본점 · 호두 깜빠뉴, 지금 12-01(화) 14:00
        with frozen_now(NOW):
            # When: 홈 메뉴의 「픽업 예약」 링크를 따라 연다
            home = self.client.get("/").content.decode("utf-8")
            link = re.search(r'<a href="([^"]+)" id="nav-reservation">픽업 예약</a>', home)
            self.assertIsNotNone(link, "홈 메뉴에 「픽업 예약」 링크가 없다")
            response = self.client.get(link.group(1))
        html = response.content.decode("utf-8")
        # Then: 응답 200, 매장(영업시간 · 휴무 요일) · 상품 목록과 기본값(내일 11:00, 1개)이 보인다
        self.assertEqual(link.group(1), "/reservations/new/")
        self.assertEqual(response.status_code, 200)
        for text in ["본점 (08:00~20:00, 월요일 휴무)", "강남점 (09:00~21:00, 일요일 휴무)", "호두 깜빠뉴", "버터 식빵",
                     'id="pickup_date" value="2026-12-02"', 'id="pickup_time" value="11:00"', 'id="quantity" value="1"']:
            with self.subTest(text=text):
                self.assertIn(text, html)

    # 기능: 픽업 시각은 영업시간 안, 마감 30분 전까지만 받는다 (RP2) · F-PICKUP-002 · T-PICKUP-002-FUNC-001
    def test_rp2_pickup_time_within_hours_until_30min_before_close(self):
        for pickup_time, expected in [("19:30", "DONE"), ("19:31", MSG_HOURS), ("08:00", "DONE"), ("07:59", MSG_HOURS)]:
            with self.subTest(pickup_time=pickup_time):
                Reservation.objects.all().delete()  # Given: 행마다 빈 예약에서 시작, 12-02(수) 2개
                with frozen_now(NOW):
                    result = reserve(self.client, self.store, WALNUT, 2, "2026-12-02", pickup_time)  # When
                self.assert_result(result, expected)  # Then
                done = expected == "DONE"
                self.assertEqual(saved_counts(), {"reservations": int(done), "notifications": int(done)})

    # 기능: 픽업은 지금부터 2시간 뒤부터 받는다 (RP3) · F-PICKUP-003 · T-PICKUP-003-FUNC-001
    def test_rp3_pickup_from_two_hours_after_now(self):
        for pickup_time, expected in [("16:00", "DONE"), ("15:59", MSG_LEAD)]:
            with self.subTest(pickup_time=pickup_time):
                Reservation.objects.all().delete()  # Given: 지금 12-01(화) 14:00, 오늘 픽업 2개
                with frozen_now(NOW):
                    result = reserve(self.client, self.store, WALNUT, 2, "2026-12-01", pickup_time)  # When
                self.assert_result(result, expected)  # Then
                done = expected == "DONE"
                self.assertEqual(saved_counts(), {"reservations": int(done), "notifications": int(done)})

    # 기능: 픽업 날짜는 오늘부터 7일 이내만 받는다 (RP4) · F-PICKUP-004 · T-PICKUP-004-FUNC-001
    def test_rp4_pickup_date_within_seven_days(self):
        for pickup_date, expected in [("2026-12-08", "DONE"), ("2026-12-09", MSG_DAYS), ("2026-11-30", MSG_DAYS)]:
            with self.subTest(pickup_date=pickup_date):
                Reservation.objects.all().delete()  # Given: 7일째(화) · 8일째(수) · 어제, 11:00 2개
                with frozen_now(NOW):
                    result = reserve(self.client, self.store, WALNUT, 2, pickup_date, "11:00")  # When
                self.assert_result(result, expected)  # Then
                done = expected == "DONE"
                self.assertEqual(saved_counts(), {"reservations": int(done), "notifications": int(done)})

    # 기능: 한 번에 1~10개만 받는다 (RP5) · F-PICKUP-005 · T-PICKUP-005-FUNC-001
    def test_rp5_quantity_one_to_ten(self):
        for quantity, expected in [(1, "DONE"), (10, "DONE"), (0, MSG_QTY), (11, MSG_QTY)]:
            with self.subTest(quantity=quantity):
                Reservation.objects.all().delete()  # Given: 12-02(수) 11:00
                with frozen_now(NOW):
                    result = reserve(self.client, self.store, WALNUT, quantity, "2026-12-02", "11:00")  # When
                self.assert_result(result, expected)  # Then
                done = expected == "DONE"
                self.assertEqual(saved_counts(), {"reservations": int(done), "notifications": int(done)})

    # 기능: 같은 시각에 몰린 예약이 하루 한도를 넘으면 남은 수량을 안내하고 거절한다 (RP6) · F-PICKUP-006 · T-PICKUP-006-FUNC-001
    def test_rp6_same_time_over_daily_limit_shows_left(self):
        # 한 행 = (상품, 같은 시각에 먼저 있던 같은 매장 · 상품 수량, 이번 수량, 정답)
        rows = [
            (WALNUT, 10, 2, "DONE"),  # 한도 12: 10 + 2 = 12 → 딱 채움
            (WALNUT, 10, 3, over_message(2)),  # 10 + 3 = 13 > 12 → 남은 2개
            (BUTTER, 18, 2, "DONE"),  # 한도를 정하지 않은 상품 20: 18 + 2 = 20
            (BUTTER, 18, 3, over_message(2)),  # 18 + 3 = 21 > 20 → 남은 2개
        ]
        for slug, prior, quantity, expected in rows:
            with self.subTest(product=slug, prior=prior, quantity=quantity):
                # Given: 12-02(수) 11:00에 같은 매장 · 상품 prior개 + 섞인 예약(강남점 같은 상품 10개 · 본점 다른 상품 10개)
                Reservation.objects.all().delete()
                other = BUTTER if slug == WALNUT else WALNUT
                for store, item, count in [(self.store, slug, prior), (self.gangnam, slug, 10), (self.store, other, 10)]:
                    self.add_prior(store, item, "2026-12-02 11:00", count)
                with frozen_now(NOW):
                    result = reserve(self.client, self.store, slug, quantity, "2026-12-02", "11:00")  # When
                self.assert_result(result, expected)  # Then
                done = expected == "DONE"
                self.assertEqual(saved_counts(), {"reservations": 3 + int(done), "notifications": int(done)})

    # 기능: 여러 규칙을 함께 어기면 우선순위가 가장 높은 안내 하나만 보인다 (PRIO) · F-PICKUP-007 · T-PICKUP-007-FUNC-001
    def test_prio_only_highest_priority_message_shown(self):
        # 한 행 = (수량, 픽업 날짜, 시각, 같은 시각에 먼저 있던 수량, 정답) — 휴무(RP1)가 섞인 경우는 C1이 맡는다
        rows = [
            (11, "2026-12-09", "07:59", 0, MSG_QTY),  # RP5 · RP4 · RP2 → 수량
            (2, "2026-12-09", "07:59", 0, MSG_DAYS),  # RP4 · RP2 → 날짜 범위
            (2, "2026-12-01", "07:59", 0, MSG_HOURS),  # RP2 · RP3 → 영업시간
            (3, "2026-12-01", "15:00", 10, MSG_LEAD),  # RP3 · RP6(10 + 3 > 12) → 2시간
        ]
        for quantity, pickup_date, pickup_time, prior, expected in rows:
            with self.subTest(quantity=quantity, pickup=f"{pickup_date} {pickup_time}"):
                Reservation.objects.all().delete()  # Given
                if prior:
                    self.add_prior(self.store, WALNUT, f"{pickup_date} {pickup_time}", prior)
                with frozen_now(NOW):
                    result = reserve(self.client, self.store, WALNUT, quantity, pickup_date, pickup_time)  # When
                self.assertEqual(result["message"], expected)  # Then: 안내 하나(결과 문구 칸 전체가 이 문장)
                self.assertEqual(saved_counts(), {"reservations": 1 if prior else 0, "notifications": 0})
