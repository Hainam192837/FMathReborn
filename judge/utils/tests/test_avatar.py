import os
import shutil
import tempfile
from io import BytesIO
from unittest import mock

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse
from PIL import Image

from judge.jinja2.gravatar import gravatar
from judge.models import Profile
from judge.models.tests.util import create_user
from judge.utils import avatar

RED, BLUE = (220, 20, 20), (20, 20, 220)


def picture(size=(600, 400), format="PNG", exif=None):
    """Red on the left, blue on the right."""
    image = Image.new("RGB", size, RED)
    image.paste(BLUE, (size[0] // 2, 0, *size))
    file = BytesIO()
    image.save(file, format, **({"exif": exif} if exif else {}))
    return SimpleUploadedFile("me." + format.lower(), file.getvalue())


class AvatarTestCase(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = create_user(username="avatar_user")

    def setUp(self):
        self.media = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.media)
        media = override_settings(MEDIA_ROOT=self.media)
        media.enable()
        self.addCleanup(media.disable)
        # The field chose its folder when the program started
        field = Profile._meta.get_field("avatar")
        storage = mock.patch.object(field, "storage", avatar.get_avatar_storage())
        storage.start()
        self.addCleanup(storage.stop)
        self.client.force_login(self.user)

    def send(self, **data):
        with self.captureOnCommitCallbacks(execute=True):
            response = self.client.post(reverse("user_edit_avatar"), data)
        self.assertRedirects(response, reverse("user_edit_profile"), fetch_redirect_response=False)
        return Profile.objects.get(user=self.user)

    def files(self):
        folder = os.path.join(self.media, "avatars")
        return os.listdir(folder) if os.path.isdir(folder) else []

    def saved(self, profile):
        image = Image.open(profile.avatar.path)
        self.assertEqual((image.format, image.size), ("WEBP", (avatar.SIDE, avatar.SIDE)))
        return image

    def assertColour(self, image, place, colour):
        for got, expected in zip(image.convert("RGB").getpixel(place), colour):
            self.assertAlmostEqual(got, expected, delta=12)

    def test_every_format_becomes_a_small_square(self):
        for format in avatar.FORMATS:
            image = self.saved(self.send(picture=picture(format=format)))
            self.assertColour(image, (20, 200), RED)
            self.assertColour(image, (360, 200), BLUE)
        self.assertEqual(len(self.files()), 1, "the older pictures are deleted")

    def test_the_chosen_part_is_used(self):
        image = self.saved(self.send(picture=picture(), crop="0,0,0.5"))
        self.assertColour(image, (370, 370), RED)
        image = self.saved(self.send(picture=picture(), crop="0.6,0.2,0.5"))
        self.assertColour(image, (5, 5), BLUE)

    def test_a_strange_part_does_no_harm(self):
        for crop in ("9,9,9", "-1,-1,-1", "0,0,0", "nan,0,1", "inf,0,1", "1,2", "a,b,c", "1e400,0,1"):
            self.saved(self.send(picture=picture(), crop=crop))

    def test_photos_are_turned_and_lose_their_exif(self):
        exif = Image.Exif()
        exif[0x0112] = 6  # Taken with the phone upright: the left side is the top
        exif[0x010F] = "Secret camera"
        image = self.saved(self.send(picture=picture(format="JPEG", exif=exif)))
        self.assertColour(image, (200, 20), RED)
        self.assertColour(image, (200, 360), BLUE)
        self.assertFalse(image.getexif())

    def test_other_files_are_refused(self):
        before = self.send(picture=picture()).avatar.name
        svg = b'<svg xmlns="http://www.w3.org/2000/svg"><script>alert(1)</script></svg>'
        cut_off = picture((900, 900)).read()[:400]
        for content in (svg, b"#include <bits/stdc++.h>", b"\0" * 100, cut_off):
            profile = self.send(picture=SimpleUploadedFile("me.png", content, "image/png"))
            self.assertEqual(profile.avatar.name, before)
        self.assertEqual(self.send(picture=picture((5100, 5000))).avatar.name, before)
        self.assertEqual(self.send().avatar.name, before)

    def test_removing_it_brings_gravatar_back(self):
        profile = self.send(picture=picture())
        self.assertEqual(gravatar(profile), f"/avatars/{profile.avatar.name}")
        profile = self.send(remove="1")
        self.assertIn("gravatar.com", gravatar(profile))
        self.assertEqual(self.files(), [])

    def test_muted_people(self):
        profile = self.send(picture=picture())
        Profile.objects.filter(pk=profile.pk).update(mute=True)
        profile.refresh_from_db()
        self.assertNotIn("/avatars/", gravatar(profile))
        self.assertEqual(self.client.post(reverse("user_edit_avatar"), {"remove": "1"}).status_code, 404)

    def test_only_by_post_and_with_an_account(self):
        self.assertEqual(self.client.get(reverse("user_edit_avatar")).status_code, 405)
        self.client.logout()
        response = self.client.post(reverse("user_edit_avatar"), {"picture": picture()})
        self.assertIn(reverse("auth_login"), response["Location"])
        self.assertEqual(self.files(), [])

    def test_the_file_goes_with_the_account(self):
        self.send(picture=picture())
        with self.captureOnCommitCallbacks(execute=True):
            self.user.delete()
        self.assertEqual(self.files(), [])
