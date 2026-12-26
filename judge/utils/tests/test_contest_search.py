from datetime import datetime, timedelta

from django.core.cache import cache
from django.test import SimpleTestCase, TestCase
from django.urls import reverse
from django.utils import timezone

from judge.models import Contest
from judge.models.tests.util import create_contest, create_contest_participation, create_organization, create_user
from judge.utils.contest_search import search_contests, search_words

GRADE_9 = "Học sinh giỏi lớp 9, năm học 2022-2023"
GRADE_12 = "Học sinh giỏi THPT, năm học 2012-2013"


class SearchWordsTestCase(SimpleTestCase):
    def assertWords(self, text, *words):
        self.assertEqual(search_words(text), list(words), text)

    def test_words_that_every_contest_could_have_are_left_out(self):
        self.assertWords("Đề thi HSG lớp 9 Quảng Nam năm 2023", "hsg", "lop9", "quang", "nam", "2023")
        self.assertWords("kỳ thi chọn HSG môn Tin học cấp tỉnh năm học 2022-2023", "hsg", "20222023")
        self.assertWords("TP. Đà Nẵng", "da", "nang")
        self.assertWords(" ?! ")

    def test_names_that_look_like_such_words_stay(self):
        self.assertWords("Hà Nam 2012", "ha", "nam", "2012")
        self.assertWords("quang nam nam 2023", "quang", "nam", "2023")
        self.assertWords("Quảng Nam học sinh giỏi", "quang", "nam", "hoc", "sinh", "gioi")
        self.assertWords("tỉnh Hà Tĩnh", "ha", "tinh")
        self.assertWords("Tin học trẻ", "tin", "hoc", "tre")
        self.assertWords("thi thử", "thi", "thu")

    def test_a_number_stays_with_its_word(self):
        self.assertWords("khối 12 vòng 2 bảng B cấp 3", "khoi12", "vong2", "bangb", "cap3")

    def test_school_years(self):
        for text in ("2022-2023", "2022 - 23", "22-23", "năm học 2022/2023"):
            self.assertWords(text, "20222023")
        self.assertWords("lớp 10, 11 2010-2011", "lop10", "11", "20102011")
        self.assertWords("10 11 2022 2024", "10", "11", "2022", "2024")


class ContestSearchTestCase(TestCase):
    @classmethod
    def setUpTestData(cls):
        for key, name, topic, year in (
            ("hsg9qn22", "HSG9 Quảng Nam 2023", GRADE_9, 2023),
            ("hsg9qb22", "HSG9 Quảng Bình 2023", GRADE_9, 2023),
            ("hsg9qn23", "HSG9 Quảng Nam 2024", "Học sinh giỏi lớp 9, năm học 2023-2024", 2024),
            ("hsg9hcm22", "HSG9 TP.HCM 2023", GRADE_9, 2023),
            ("hsg12hn12", "HSG12 Hà Nội 2013", GRADE_12, 2013),
            ("hsg12la11", "HSG12 Long An 2011", "Học sinh giỏi lớp 12, năm học 2011-2012", 2011),
            ("hsg12la12", "HSG12 Long An 2012", GRADE_12, 2012),
            ("hsg12hp12", "HSG12 Hải Phòng 2013", GRADE_12, 2013),
            ("hsg12tn12", "HSG12 Tây Ninh 2013", f"{GRADE_12} (ngày thứ hai)", 2013),
            ("hsg10cm12", "HSG10 Cà Mau 2013", "Học sinh giỏi lớp 10, 11, năm học 2012-2013", 2013),
            ("hsg12bp18", "HSG12 Bình Phước 18", "Học sinh giỏi lớp 12, năm học 2018-2019", 2019),
            ("hsg12dl16v2", "TST Đắk Lắk 2016 V2", "Chọn đội tuyển quốc gia (vòng 2)", 2016),
            ("tuan5", "Luyện tập tuần 5", "", 2024),
        ):
            start = timezone.make_aware(datetime(year, 1, 1, 0, 30))
            create_contest(key=key, name=name, topic=topic, start_time=start, end_time=start + timedelta(hours=3))

    def assertFinds(self, text, *keys):
        found = search_contests(Contest.objects.all(), text).values_list("key", flat=True)
        self.assertEqual(sorted(found), sorted(keys), text)

    def test_province(self):
        # "năm học" must not count as the "nam" of Quảng Nam
        for text in ("Quảng Nam", "quang nam", "quangnam", "QUẢNG  NAM", "tỉnh Quảng Nam"):
            self.assertFinds(text, "hsg9qn22", "hsg9qn23")
        self.assertFinds("quảng", "hsg9qn22", "hsg9qn23", "hsg9qb22")
        self.assertFinds("vĩnh long")

    def test_other_names_of_a_province(self):
        for text in ("tphcm", "TP HCM", "tp.hcm", "Thành phố Hồ Chí Minh", "sài gòn", "hcm 9"):
            self.assertFinds(text, "hsg9hcm22")
        self.assertFinds("đắc lắc", "hsg12dl16v2")

    def test_grade(self):
        grade_12 = ["hsg12hn12", "hsg12hp12", "hsg12tn12", "hsg12dl16v2", "hsg12bp18", "hsg12la11", "hsg12la12"]
        for text in ("lớp 12", "hsg12", "HSG 12", "12", "khối 12"):
            self.assertFinds(text, *grade_12)
        for text in ("lớp 11", "hsg11", "cà mau 10"):
            self.assertFinds(text, "hsg10cm12")
        self.assertFinds("thpt", *grade_12, "hsg10cm12")
        self.assertFinds("cấp 2", "hsg9qn22", "hsg9qn23", "hsg9qb22", "hsg9hcm22")

    def test_year(self):
        self.assertFinds("năm 2023", "hsg9qn22", "hsg9qb22", "hsg9hcm22")
        for text in ("quảng nam 2023", "quảng nam 23", "quảng nam 2022-2023", "quảng nam 22-23"):
            self.assertFinds(text, "hsg9qn22")
        self.assertFinds("quảng nam 2025")
        # The year in the name or of the start, by the clock of the site
        self.assertFinds("2024", "hsg9qn23", "tuan5")
        self.assertFinds("2018", "hsg12bp18")
        self.assertFinds("2019", "hsg12bp18")
        # The 12 of HSG12 is not 2012
        self.assertFinds("long an 2012", "hsg12la12")
        # No exam of Quảng Bình was in 2022, but the school year began then
        self.assertFinds("quảng bình 2022", "hsg9qb22")

    def test_whole_words_come_first(self):
        self.assertFinds("hải", "hsg12hp12")
        self.assertFinds("hà", "hsg12hn12")
        self.assertFinds("quảng b", "hsg9qb22")
        self.assertFinds("qua nam")

    def test_the_id_and_the_topic(self):
        self.assertFinds("hsg9qn22", "hsg9qn22")
        self.assertFinds("tst", "hsg12dl16v2")
        self.assertFinds("vòng 2", "hsg12dl16v2")
        self.assertFinds("tuần 5", "tuan5")

    def test_a_hidden_topic_cannot_be_guessed(self):
        contest = Contest.objects.get(key="hsg12tn12")
        self.assertFinds("ngày thứ hai", "hsg12tn12")
        contest.is_public_contest = contest.is_private = True
        contest.save()
        self.assertFinds("ngày thứ hai")
        self.assertFinds("tây ninh lớp 12", "hsg12tn12")

    def test_nothing_to_look_for(self):
        self.assertEqual(search_contests(Contest.objects.all(), "").count(), 13)


class ContestListTestCase(TestCase):
    @classmethod
    def setUpTestData(cls):
        now = timezone.now()
        day = timedelta(days=1)
        for number in range(21):
            create_contest(key=f"hue{number}", name=f"HSG9 Huế {number}", is_visible=True, end_time=now - day)
        create_contest(key="cu", name="HSG9 Hà Nội", is_visible=True, end_time=now - day)
        create_contest(key="dang", name="HSG12 Hà Nội", is_visible=True)
        create_contest(key="sap", name="HSG10 Hà Nội", is_visible=True, start_time=now + day, end_time=now + 2 * day)
        create_contest(key="an", name="HSG11 Hà Nội", is_visible=False, end_time=now - day)
        cls.user = create_user(username="hocsinh")
        cls.organization = create_organization(name="Trường A")

    def setUp(self):
        cache.clear()

    def show(self, **query):
        return self.client.get(reverse("contest_list"), query)

    def keys(self, response):
        context = response.context_data
        joined = [participation.contest for participation in context["active_participations"]]
        contests = [*context["past_contests"], *context["current_contests"], *context["future_contests"], *joined]
        return sorted(contest.key for contest in contests)

    def test_search_in_every_part_of_the_list(self):
        response = self.show(search="hà nội")
        self.assertEqual(self.keys(response), ["cu", "dang", "sap"])
        self.assertContains(response, "3 contests match “hà nội”.")
        self.assertContains(response, 'value="hà nội"')
        self.assertContains(self.show(search="hà nội lớp 9"), "1 contest matches “hà nội lớp 9”.")

    def test_joined_contests_are_searched_too(self):
        create_contest_participation(contest=Contest.objects.get(key="dang"), user=self.user.profile)
        self.client.force_login(self.user)
        response = self.show(search="hà nội")
        self.assertEqual(self.keys(response), ["cu", "dang", "sap"])
        self.assertContains(response, "3 contests match")
        self.assertEqual(self.keys(self.show(search="hà nội 9")), ["cu"])

    def test_the_search_goes_along_to_the_next_page(self):
        response = self.show(search="huế")
        self.assertContains(response, "21 contests match “huế”.")
        self.assertContains(response, "?search=hu%E1%BA%BF&amp;page=2#past-contests")
        self.assertEqual(len(self.keys(self.show(search="huế", page=2))), 1)

    def test_nothing_found(self):
        response = self.show(search="<b>vĩnh long")
        self.assertEqual(self.keys(response), [])
        self.assertContains(response, "No contest matches “&lt;b&gt;vĩnh long”.")
        self.assertNotContains(response, "<b>vĩnh long")
        self.assertNotContains(response, "No contest is scheduled yet")

    def test_the_list_without_a_search(self):
        response = self.show()
        self.assertEqual(response.context_data["paginator"].count, 22)
        self.assertNotContains(response, "Show all contests")

    def test_organization(self):
        contest = Contest.objects.get(key="cu")
        contest.organizations.add(self.organization)
        self.assertEqual(self.keys(self.show(organizations=self.organization.id)), ["cu"])
        self.assertEqual(self.keys(self.show(organizations=self.organization.id, search="huế")), [])
        for nonsense in ("", "abc"):
            self.assertEqual(self.show(organizations=nonsense).context_data["paginator"].count, 22)
