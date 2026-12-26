from datetime import date

from django.contrib.auth.models import Group, User
from django.test import TestCase

from .models import Anomaly, Buildings, Distrust


class SummaryTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user(username="employee")
        cls.user.groups.add(Group.objects.create(name="A"))

        def add_row(branch, number, month):
            return Buildings.objects.create(
                branch=branch,
                building_id=number,
                d_day_id=date(2026, month, 1),
                build_code=str(number),
                full_address=f"ул. Лесная, д. {number}",
            )

        october = add_row("A", 101, 10)
        november = add_row("A", 101, 11)
        add_row("A", 102, 11)
        other_branch = add_row("B", 201, 11)

        Anomaly.objects.bulk_create([
            Anomaly(building=row, branch=row.branch, d_day_id=row.d_day_id,
                    type_id=1 if active else 2, is_active=active)
            for row, active in [
                (october, True),
                (november, True),
                (november, True),
                (november, False),
                (other_branch, True),
            ]
        ])
        Distrust.objects.bulk_create([
            Distrust(building=november, branch="A", d_day_id=november.d_day_id)
            for _ in range(3)
        ])

    def setUp(self):
        self.client.force_login(self.user)

    def rows(self, branch="A", **changes):
        params = dict(start_period="10.2026", end_period="11.2026",
                      draw=4, start=0, length=10)
        return self.client.post(f"/buildings/{branch}/", params | changes)

    def test_summary(self):
        """Проверяет порядок строк, счётчики и число SQL-запросов."""
        with self.assertNumQueries(6):
            result = self.rows().json()
        self.assertEqual(result["draw"], 4)
        self.assertEqual(result["recordsTotal"], 3)
        self.assertEqual(result["recordsFiltered"], 3)
        self.assertEqual([
            (r["build_code"], r["d_day_id"], r["anomalies"], r["distrusts"])
            for r in result["data"]
        ], [
            ("101", "2026-11-01", 2, 3),
            ("102", "2026-11-01", 0, 0),
            ("101", "2026-10-01", 1, 0),
        ])

    def test_events_from_other_branch_or_month(self):
        """События другого филиала или месяца не попадают в счётчики."""
        row = Buildings.objects.get(building_id=102)
        Anomaly.objects.create(building=row, branch="B", d_day_id=row.d_day_id,
                               type_id=1, is_active=True)
        Distrust.objects.create(building=row, branch="A", d_day_id="2026-10-01")
        result = self.rows().json()["data"][1]
        self.assertEqual((result["anomalies"], result["distrusts"]), (0, 0))

    def test_page(self):
        """Проверяет фильтр по месяцу, вторую страницу и общее число строк."""
        result = self.rows(start_period="11.2026", start=1, length=1).json()
        self.assertEqual(result["recordsTotal"], 3)
        self.assertEqual(result["recordsFiltered"], 2)
        self.assertEqual([r["build_code"] for r in result["data"]], ["102"])

    def test_other_branch(self):
        """Запрос к сводке чужого филиала возвращает 403."""
        self.assertEqual(self.rows(branch="B").status_code, 403)

    def test_bad_period(self):
        """Некорректный месяц или обратный интервал возвращает 400."""
        for month in ["", "1.2026", "13.2026", "12.2026"]:
            with self.subTest(month=month):
                self.assertEqual(self.rows(start_period=month).status_code, 400)
