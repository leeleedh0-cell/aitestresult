"""문제 3 픽업 예약 — 재현 테스트. 고치기 전에는 실패가 정상이고, 고친 뒤 통과해야 한다.

정답은 업무 규칙(docs/rules-3.md RP1 · RP6, 결정 테이블 E2 · E3 · E8 · E9)으로 정한 결과다. 지금 화면 결과를 옮겨 적지 않는다.
지금 시각은 2026-12-01(화) 14:00 서울로 고정한다.
"""

import re

from django.test import TestCase

from catalog.tests.factories import make_category, make_product
from reservations.models import DailyCapacity, Reservation
from reservations.tests.flow import at, frozen_now, make_pickup_store, product, reserve, saved_counts

NOW = "2026-12-01 14:00"  # 화요일
WALNUT = "walnut-campagne"  # 본점 하루 한도 12개
DONE = re.compile(r"예약 완료: 확인 번호 P\d{5}")


def closed_message(weekday, store_name):
    return f"선택한 날({weekday}요일)은 {store_name} 휴무일입니다."


def over_message(left):
    return f"선택한 날의 예약 가능 수량을 넘었습니다(남은 수량 {left}개)."


class PickupProblemTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.store = make_pickup_store("본점", opens=8, closes=20, closed_weekday=0)  # 08:00~20:00, 월요일 휴무
        bread = make_category("깜빠뉴", "bread", display_order=1)
        make_product("호두 깜빠뉴", bread, slug=WALNUT)
        DailyCapacity.objects.create(store=cls.store, product=product(WALNUT), daily_limit=12)

    def assert_result(self, result, expected, saved_before):
        """접수면 확인 번호 꼴 · 예약 1건과 알림 1건이 늘고, 거절이면 안내 문구 그대로 · 아무것도 늘지 않는다."""
        done = expected == "DONE"
        if done:
            self.assertTrue(DONE.fullmatch(result["message"]), f"예약 완료여야 하는데 「{result['message']}」")
        else:
            self.assertEqual(result["message"], expected)
        self.assertEqual(saved_counts(), {"reservations": saved_before["reservations"] + int(done),
                                          "notifications": saved_before["notifications"] + int(done)})

    # 기능: 휴무 요일에는 거절하고, 휴무가 아닌 요일에는 받는다 (C1) · F-PICKUP-008 · T-PICKUP-008-REG-001
    def test_c1_closed_weekday_rejected_open_weekday_accepted(self):
        # 한 행 = (픽업 날짜, 정답) — 본점 월요일 휴무, 11:00 2개 (E2 · E3)
        for pickup_date, expected in [("2026-12-07", closed_message("월", "본점")), ("2026-12-06", "DONE")]:
            with self.subTest(pickup_date=pickup_date):
                Reservation.objects.all().delete()  # Given: 빈 예약
                with frozen_now(NOW):
                    result = reserve(self.client, self.store, WALNUT, 2, pickup_date, "11:00")  # When
                self.assert_result(result, expected, {"reservations": 0, "notifications": 0})  # Then

    # 기능: 휴무 요일에는 거절하고, 휴무가 아닌 요일에는 받는다 (C1) · F-PICKUP-008 · T-PICKUP-008-REG-002
    def test_c1_other_stores_closed_weekday(self):
        # 한 행 = (매장, 여는 · 닫는 시각, 휴무 요일 번호 0=월, 픽업 날짜, 정답) — 매장 설정은 seed와 같다, 11:00 2개
        rows = [
            ("강남점", 9, 21, 6, "2026-12-06", closed_message("일", "강남점")),  # 일요일 휴무 → 일요일 거절
            ("강남점", 9, 21, 6, "2026-12-05", "DONE"),  # 토요일은 받는다(한 칸 앞)
            ("판교점", 10, 20, 1, "2026-12-08", closed_message("화", "판교점")),  # 화요일 휴무 → 화요일 거절
            ("판교점", 10, 20, 1, "2026-12-07", "DONE"),  # 월요일은 받는다(한 칸 앞)
            ("일산점", 9, 19, 2, "2026-12-02", closed_message("수", "일산점")),  # 수요일 휴무 → 수요일 거절
            ("일산점", 9, 19, 2, "2026-12-08", "DONE"),  # 화요일은 받는다(한 칸 앞)
        ]
        stores = {}
        for name, opens, closes, closed_weekday, pickup_date, expected in rows:
            with self.subTest(store=name, pickup_date=pickup_date):
                # Given: 그 매장(seed와 같은 영업시간 · 휴무 요일), 빈 예약
                if name not in stores:
                    stores[name] = make_pickup_store(name, opens=opens, closes=closes, closed_weekday=closed_weekday)
                Reservation.objects.all().delete()
                with frozen_now(NOW):
                    result = reserve(self.client, stores[name], WALNUT, 2, pickup_date, "11:00")  # When
                self.assert_result(result, expected, {"reservations": 0, "notifications": 0})  # Then

    # 기능: 하루 한도는 시각이 달라도 그날 합계로 센다 (C2) · F-PICKUP-009 · T-PICKUP-009-REG-001
    def test_c2_daily_limit_counts_whole_day(self):
        # 한 행 = (먼저 있던 예약 일시, 이번 픽업 12-02 시각, 수량, 정답) — 한도 12, 먼저 있던 예약 10개 (E8 · E9)
        rows = [
            ("2026-12-02 11:00", "12:00", 3, over_message(2)),  # 같은 날 다른 시각: 10 + 3 = 13 > 12
            ("2026-12-02 11:00", "12:00", 2, "DONE"),  # 같은 날 다른 시각: 10 + 2 = 12 딱 채움
            ("2026-12-03 11:00", "12:00", 10, "DONE"),  # 다른 날의 10개는 세지 않는다: 0 + 10 ≤ 12
        ]
        for prior_at, pickup_time, quantity, expected in rows:
            with self.subTest(prior=prior_at, pickup_time=pickup_time, quantity=quantity):
                # Given: 본점 · 호두 깜빠뉴 예약 10개가 먼저 있다
                Reservation.objects.all().delete()
                Reservation.objects.create(store=self.store, product=product(WALNUT), quantity=10,
                                           pickup_at=at(prior_at), created_at=at(NOW))
                with frozen_now(NOW):
                    result = reserve(self.client, self.store, WALNUT, quantity, "2026-12-02", pickup_time)  # When
                self.assert_result(result, expected, {"reservations": 1, "notifications": 0})  # Then

    # 기능: 하루 한도는 시각이 달라도 그날 합계로 센다 (C2) · F-PICKUP-009 · T-PICKUP-009-REG-002
    def test_c2_day_boundary_is_seoul_date(self):
        # 한 행 = (먼저 있던 예약 일시(서울), 이번 픽업 12-02 12:00 수량, 정답) — 저장은 UTC라 서울 08:00은 UTC 전날 23:00
        rows = [
            ("2026-12-02 08:00", 3, over_message(2)),  # 서울 12-02(UTC 12-01 23:00) 10개는 12-02에 센다: 13 > 12
            ("2026-12-03 08:00", 10, "DONE"),  # 서울 12-03(UTC 12-02 23:00) 10개는 12-02에 세지 않는다: 10 ≤ 12
        ]
        for prior_at, quantity, expected in rows:
            with self.subTest(prior=prior_at, quantity=quantity):
                # Given: 본점 · 호두 깜빠뉴 예약 10개가 먼저 있다
                Reservation.objects.all().delete()
                Reservation.objects.create(store=self.store, product=product(WALNUT), quantity=10,
                                           pickup_at=at(prior_at), created_at=at(NOW))
                with frozen_now(NOW):
                    result = reserve(self.client, self.store, WALNUT, quantity, "2026-12-02", "12:00")  # When
                self.assert_result(result, expected, {"reservations": 1, "notifications": 0})  # Then
