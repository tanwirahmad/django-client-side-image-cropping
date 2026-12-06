import base64
import io
import unittest

import django
from django.conf import settings

if not settings.configured:
    settings.configure(
        SECRET_KEY="test",
        INSTALLED_APPS=["django.contrib.staticfiles", "client_side_image_cropping"],
        STATIC_URL="/static/",
        MEDIA_URL="/media/",
        TEMPLATES=[{"BACKEND": "django.template.backends.django.DjangoTemplates", "APP_DIRS": True}],
        USE_I18N=False,
    )
django.setup()

from django import forms
from PIL import Image

from client_side_image_cropping import ClientsideCroppingWidget


def image_data():
    image = io.BytesIO()
    Image.new("RGB", (2, 2), "red").save(image, format="PNG")
    return "data:image/png;base64," + base64.b64encode(image.getvalue()).decode()


class ImageForm(forms.Form):
    image = forms.ImageField(
        required=False,
        widget=ClientsideCroppingWidget(width=100, height=80, format="png"),
    )


class WidgetTests(unittest.TestCase):
    def test_default_preview_and_direct_render(self):
        widget = ClientsideCroppingWidget(width=100, height=80)
        html = widget.render("image", None)
        self.assertIn("width: 100px; height: 80px", html)
        self.assertIn("dcsic_delete_image", html)

    def test_form_render_respects_required_and_custom_previews(self):
        class RequiredForm(forms.Form):
            image = forms.ImageField(widget=ClientsideCroppingWidget(100, 80, 20, 30))

        html = str(RequiredForm())
        self.assertIn("width: 20px; height: 30px", html)
        self.assertNotIn("dcsic_delete_image", html)

    def test_image_upload_is_validated_by_django(self):
        form = ImageForm({"image": image_data()})
        self.assertTrue(form.is_valid(), form.errors)
        uploaded = form.cleaned_data["image"]
        self.assertEqual(uploaded.content_type, "image/png")
        self.assertTrue(uploaded.name.endswith(".png"))
        self.assertEqual(uploaded.image.size, (2, 2))

    def test_invalid_image_is_rejected(self):
        data = "data:image/png;base64," + base64.b64encode(b"not an image").decode()
        form = ImageForm({"image": data})
        self.assertFalse(form.is_valid())
        self.assertIn("image", form.errors)

    def test_malformed_upload_is_rejected(self):
        for value in ("invalid", "data:image/png;base64,%%%", "data:text/plain;base64,YQ=="):
            with self.subTest(value=value):
                form = ImageForm({"image": value})
                self.assertFalse(form.is_valid())
                self.assertIn("image", form.errors)

    def test_clear_and_unchanged_values(self):
        for data, expected in (({"image": "clear"}, False), ({}, None)):
            with self.subTest(data=data):
                form = ImageForm(data)
                self.assertTrue(form.is_valid(), form.errors)
                self.assertIs(form.cleaned_data["image"], expected)


if __name__ == "__main__":
    unittest.main()
