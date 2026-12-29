import os
import shutil
import struct
import tempfile
from datetime import timedelta
from io import BytesIO
from unittest import mock

from django.contrib.auth.models import AnonymousUser
from django.core.cache import cache
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import SimpleTestCase, TestCase, override_settings
from django.urls import reverse
from django.utils import timezone
from django.utils.translation import gettext
from PIL import Image

from judge.models import Video, WikiPage
from judge.models.tests.util import (
    create_contest,
    create_contest_participation,
    create_problem,
    create_solution,
    create_user,
)
from judge.models.video import check_steps
from judge.sitemap import VideoSitemap
from judge.utils import video as video_files
from judge.utils.video import read_mp4
from judge.views.video import in_groups


def box(name, *content):
    content = b"".join(content)
    return struct.pack(">I4s", len(content) + 8, name) + content


def track(kind, made_with):
    handler = box(b"hdlr", bytes(8), kind, bytes(13))
    sample = box(b"stsd", bytes(4), struct.pack(">I", 1), box(made_with, bytes(70)))
    return box(b"trak", box(b"tkhd", bytes(84)), box(b"mdia", handler, box(b"minf", box(b"stbl", sample))))


def mp4(seconds=95, made_with=b"avc1", sound=False, name="film.mp4", long_box=False, first=b""):
    length = (
        struct.pack(">B3xQQIQ", 1, 0, 0, 1000, seconds * 1000)
        if long_box
        else struct.pack(">B3xIIII", 0, 0, 0, 1000, seconds * 1000)
    )
    tracks = [track(b"vide", made_with)] + ([track(b"soun", b"mp4a")] if sound else [])
    content = box(b"ftyp", b"isom") + first + box(b"moov", box(b"mvhd", length, bytes(80)), *tracks)
    return SimpleUploadedFile(name, content, "video/mp4")


def picture(name="cover.png"):
    file = BytesIO()
    Image.new("RGB", (32, 18), (20, 20, 220)).save(file, "PNG")
    return SimpleUploadedFile(name, file.getvalue(), "image/png")


class ReadMp4TestCase(SimpleTestCase):
    def test_length_and_sound(self):
        self.assertEqual(read_mp4(mp4(95)), (95, False))
        self.assertEqual(read_mp4(mp4(7, sound=True)), (7, True))
        self.assertEqual(read_mp4(mp4(7, long_box=True)), (7, False))

    def test_the_pictures_may_come_before_what_describes_them(self):
        # Their box may also use the long way to write its size
        pictures = struct.pack(">I4sQ", 1, b"mdat", 16 + 5000) + bytes(5000)
        self.assertEqual(read_mp4(mp4(12, first=pictures)), (12, False))

    def test_the_file_can_be_saved_afterwards(self):
        file = mp4()
        read_mp4(file)
        self.assertEqual(file.tell(), 0)

    def test_other_files_are_turned_down(self):
        good = mp4().read()
        for content in (b"", b"not a video" * 40, good[: len(good) // 2], good[:-3], bytes(400), box(b"ftyp", b"isom")):
            with self.subTest(content[:12]), self.assertRaisesMessage(ValidationError, "not an MP4 video"):
                read_mp4(SimpleUploadedFile("film.mp4", content))

    def test_what_some_browsers_cannot_play_is_turned_down(self):
        with self.assertRaisesMessage(ValidationError, "Not every browser"):
            read_mp4(mp4(made_with=b"hvc1"))
        with self.assertRaisesMessage(ValidationError, "Not every browser"):
            read_mp4(mp4(made_with=b"av01", sound=True))

    def test_large_files_are_turned_down(self):
        with mock.patch.object(video_files, "MAX_FILE_SIZE", 100):
            with self.assertRaisesMessage(ValidationError, "larger than 100 MB"):
                read_mp4(mp4())


class StepsTestCase(SimpleTestCase):
    def test_steps_are_read(self):
        video = Video(steps="0:03 The first\n\n  1:05 The second, 2:00 long \n12:00 The last")
        self.assertEqual(
            video.get_steps(),
            [(3, "0:03", "The first"), (65, "1:05", "The second, 2:00 long"), (720, "12:00", "The last")],
        )
        self.assertEqual(Video().get_steps(), [])

    def test_the_line_that_is_wrong_is_named(self):
        check_steps("0:03 The first\n\n0:10 The second")
        for steps in ("0:03 The first\nno time", "0:03 The first\n0:70 no such time", "0:03 The first\n0:05"):
            with self.subTest(steps), self.assertRaisesMessage(ValidationError, "Line 2 "):
                check_steps(steps)

    def test_length(self):
        self.assertEqual(
            [Video(seconds=seconds).length for seconds in (0, 9, 95, 600)], ["0:00", "0:09", "1:35", "10:00"]
        )


class VideoPagesTestCase(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.student = create_user(username="video_student")
        cls.admin = create_user(username="video_admin", is_staff=True, is_superuser=True)
        cls.page = WikiPage.objects.create(title="Loops", slug="loops", summary="A", content="A")
        cls.problem = create_problem(code="stars", name="Stars", is_public=True)
        cls.guide = create_solution(problem=cls.problem, content="Look closely.", is_public=True)
        cls.algorithm = cls.add("Loops run", order=1, page=cls.page, steps="0:03 It starts")
        cls.solving = cls.add("Two stars", order=2, problem=cls.problem)
        cls.hidden = cls.add("Not ready", order=3, page=cls.page, visible=False)

    @classmethod
    def add(cls, title, **fields):
        slug = title.lower().replace(" ", "-")
        return Video.objects.create(
            title=title,
            slug=slug,
            summary=f"About {title}",
            file=f"{slug}.mp4",
            poster=f"{slug}.jpg",
            seconds=95,
            **fields,
        )

    def setUp(self):
        cache.clear()

    def assertSeen(self, *videos, user=None):
        """In the list, on its own page, in the wiki and in the guide, a video is there or nowhere."""
        cache.clear()
        if user:
            self.client.force_login(user)
        listed = self.client.get(reverse("video_list"))
        page = self.client.get(self.page.get_absolute_url())
        guide = self.client.get(reverse("problem_editorial", args=["stars"]))
        for video in (self.algorithm, self.solving, self.hidden):
            seen = video in videos
            with self.subTest(video.title, seen=seen):
                (self.assertContains if seen else self.assertNotContains)(listed, video.get_absolute_url())
                own = self.client.get(video.get_absolute_url())
                self.assertEqual(own.status_code, 200 if seen else 404)
                (self.assertContains if seen else self.assertNotContains)(
                    own, video.file.url, status_code=own.status_code
                )
                if video.page:
                    (self.assertContains if seen else self.assertNotContains)(page, video.file.url)
                elif guide.status_code == 200:
                    (self.assertContains if seen else self.assertNotContains)(guide, video.file.url)

    def test_visitors_see_what_is_public(self):
        self.assertSeen(self.algorithm, self.solving)
        self.assertEqual(list(VideoSitemap().items()), [self.algorithm, self.solving])

    def test_admins_see_everything(self):
        self.assertSeen(self.algorithm, self.solving, self.hidden, user=self.admin)

    def test_a_video_about_a_problem_is_as_open_as_its_guide(self):
        for changes, problem_changes in (
            ({"is_public": False}, {}),
            ({"publish_on": timezone.now() + timedelta(hours=1)}, {}),
            ({}, {"is_public": False}),
        ):
            with self.subTest(changes or problem_changes):
                old = {name: getattr(self.guide, name) for name in changes}
                type(self.guide).objects.filter(pk=self.guide.pk).update(**changes)
                type(self.problem).objects.filter(pk=self.problem.pk).update(**problem_changes)
                self.assertSeen(self.algorithm, user=self.student)
                self.assertEqual(list(Video.objects.for_visitor(AnonymousUser())), [self.algorithm])
                type(self.guide).objects.filter(pk=self.guide.pk).update(**old)
                type(self.problem).objects.filter(pk=self.problem.pk).update(is_public=True)
        self.assertSeen(self.algorithm, self.solving, user=self.student)
        self.guide.delete()
        self.assertEqual(list(Video.objects.for_visitor(self.student)), [self.algorithm])

    def test_in_a_contest_the_videos_about_problems_are_gone(self):
        now = timezone.now()
        contest = create_contest(
            key="videocontest", start_time=now - timedelta(hours=1), end_time=now + timedelta(hours=1), is_visible=True
        )
        for user in (self.student, self.admin):
            profile = user.profile
            profile.current_contest = create_contest_participation(contest=contest, user=profile)
            profile.save()
            self.client.force_login(user)
            with self.subTest(user.username):
                listed = self.client.get(reverse("video_list"))
                self.assertContains(listed, self.algorithm.get_absolute_url())
                self.assertNotContains(listed, self.solving.get_absolute_url())
                self.assertEqual(self.client.get(self.solving.get_absolute_url()).status_code, 404)
                self.assertNotContains(self.client.get(reverse("wiki")), self.solving.get_absolute_url())

    def test_the_list_has_the_topics_of_the_wiki(self):
        for order, (topic, title) in enumerate((("Graphs", "BFS"), ("Strings", "Hash"), ("Graphs", "Trees")), 4):
            page = WikiPage.objects.create(title=title, slug=title.lower(), topic=topic, summary="A", content="A")
            self.add(f"{title} runs", order=order, page=page)
        with self.assertNumQueries(1):
            videos = Video.objects.for_visitor(self.admin).select_related("page").defer("page__content")
            groups = [(name, [video.title for video in own]) for name, own in in_groups(videos)]
        self.assertEqual(
            groups,
            [
                ("Graphs", ["BFS runs", "Trees runs"]),
                ("Strings", ["Hash runs"]),
                (gettext("Other"), ["Loops run", "Not ready"]),
                (gettext("Hard problems"), ["Two stars"]),
            ],
        )
        # "Next video" follows the list, not the numbers
        own = self.client.get(reverse("video", args=["bfs-runs"]))
        self.assertContains(own, f'href="{reverse("video", args=["trees-runs"])}" rel="next"')

    def test_the_wiki_marks_its_pages_with_a_video(self):
        WikiPage.objects.create(title="Plain", slug="plain", summary="B", content="B")
        home = self.client.get(reverse("wiki"))
        self.assertContains(home, "fa-circle-play", count=1)
        self.assertContains(home, self.algorithm.get_absolute_url())
        Video.objects.all().delete()
        home = self.client.get(reverse("wiki"))
        self.assertNotContains(home, "fa-circle-play")
        self.assertNotContains(home, reverse("video_list"))

    def test_the_problem_says_that_its_guide_has_a_video(self):
        address = reverse("problem_detail", args=["stars"])
        self.assertContains(self.client.get(address), "fa-circle-play")
        self.solving.delete()
        self.assertNotContains(self.client.get(address), "fa-circle-play")

    def test_a_page_leads_on(self):
        own = self.client.get(self.algorithm.get_absolute_url())
        self.assertContains(own, f'href="{self.page.get_absolute_url()}"')
        self.assertContains(own, f'href="{self.solving.get_absolute_url()}" rel="next"')
        self.assertContains(own, 'data-second="3"')
        WikiPage.objects.filter(pk=self.page.pk).update(visible=False)
        self.assertNotContains(
            self.client.get(self.algorithm.get_absolute_url()), f'href="{self.page.get_absolute_url()}"'
        )

    def test_only_a_film_with_sound_has_a_button_for_it(self):
        self.assertNotContains(self.client.get(self.algorithm.get_absolute_url()), 'data-part="sound"')
        Video.objects.filter(pk=self.algorithm.pk).update(has_sound=True)
        self.assertContains(self.client.get(self.algorithm.get_absolute_url()), 'data-part="sound"')


class VideoAdminTestCase(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.admin = create_user(username="video_admin", is_staff=True, is_superuser=True)

    def setUp(self):
        self.media = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.media)
        media = override_settings(MEDIA_ROOT=self.media)
        media.enable()
        self.addCleanup(media.disable)
        # The fields chose their folder when the program started
        for name in ("file", "poster"):
            storage = mock.patch.object(Video._meta.get_field(name), "storage", video_files.get_video_storage())
            storage.start()
            self.addCleanup(storage.stop)
        self.client.force_login(self.admin)

    def files(self):
        folder = os.path.join(self.media, "videos")
        return sorted(os.listdir(folder)) if os.path.isdir(folder) else []

    def save(self, video=None, **data):
        address = reverse("admin:judge_video_change", args=[video.pk]) if video else reverse("admin:judge_video_add")
        data = {"title": "Cắt cầu", "slug": "", "summary": "A", "steps": "", "order": 0, "visible": "on", **data}
        with self.captureOnCommitCallbacks(execute=True):
            return self.client.post(address, data)

    def test_a_video_from_the_first_file_to_the_last(self):
        self.assertEqual(self.save(file=mp4(95, sound=True), poster=picture()).status_code, 302)
        video = Video.objects.get()
        self.assertEqual((video.slug, video.seconds, video.has_sound), ("cat-cau", 95, True))
        first = self.files()
        self.assertEqual(len(first), 2)
        for name in first:
            self.assertRegex(name, r"^cat-cau-[0-9a-f]{8}\.(mp4|png)$")

        # Another film: its length is read again, and the old file goes
        self.assertEqual(self.save(video, slug="cat-cau", file=mp4(30)).status_code, 302)
        video.refresh_from_db()
        self.assertEqual((video.seconds, video.has_sound), (30, False))
        second = self.files()
        self.assertEqual(len(second), 2)
        self.assertEqual(len({*first} & {*second}), 1)

        # Only words: the files stay
        self.assertEqual(self.save(video, slug="cat-cau", summary="B").status_code, 302)
        self.assertEqual(self.files(), second)
        video.refresh_from_db()
        self.assertEqual((video.summary, video.seconds), ("B", 30))

        # Without the picture
        self.assertEqual(self.save(video, **{"slug": "cat-cau", "poster-clear": "on"}).status_code, 302)
        self.assertEqual(self.files(), [os.path.basename(video.file.name)])

        with self.captureOnCommitCallbacks(execute=True):
            self.client.post(reverse("admin:judge_video_delete", args=[video.pk]), {"post": "yes"})
        self.assertFalse(Video.objects.exists())
        self.assertEqual(self.files(), [])

    def test_nothing_is_kept_of_what_is_turned_down(self):
        for file, words in (
            (SimpleUploadedFile("film.mp4", b"not a video" * 40), "MP4"),
            (mp4(name="film.html"), "MP4"),
            (mp4(made_with=b"hvc1"), "H.264"),
        ):
            with self.subTest(file.name):
                response = self.save(file=file, poster=picture())
                self.assertEqual(response.status_code, 200)
                self.assertEqual(len(response.context["adminform"].form.errors["file"]), 1)
                self.assertIn(words, response.context["adminform"].form.errors["file"][0])
        self.assertFalse(Video.objects.exists())
        self.assertEqual(self.files(), [])

    def test_the_order_can_be_changed_in_the_list(self):
        self.save(file=mp4())
        video = Video.objects.get()
        data = {"form-TOTAL_FORMS": 1, "form-INITIAL_FORMS": 1, "form-0-id": video.pk, "form-0-order": 7, "_save": "x"}
        self.assertEqual(self.client.post(reverse("admin:judge_video_changelist"), data).status_code, 302)
        video.refresh_from_db()
        self.assertEqual((video.order, video.seconds), (7, 95))
        self.assertEqual(len(self.files()), 1)

    def test_only_those_who_may_add_videos_do(self):
        self.client.force_login(create_user(username="video_staff", is_staff=True))
        self.assertEqual(self.save(file=mp4()).status_code, 403)
        self.assertFalse(Video.objects.exists())
