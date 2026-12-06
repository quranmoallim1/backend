"""Form widgets used by the academy admin."""
from django import forms


class CKEditorWidget(forms.Textarea):
    """A textarea enhanced by the self-hosted CKEditor 5 build."""

    def __init__(self, attrs=None):
        merged = {
            "rows": 18,
            "class": "vLargeTextField",
            "data-ckeditor5": "true",
        }
        if attrs:
            merged.update(attrs)
        super().__init__(merged)

    class Media:
        css = {"all": ("academy/ckeditor5.css",)}
        js = ("academy/ckeditor5.js",)


class CloudinaryImageWidget(forms.HiddenInput):
    """Stores the uploaded Cloudinary URL while presenting an image picker."""

    template_name = "academy/widgets/cloudinary_image.html"

    class Media:
        css = {"all": ("academy/cloudinary_image.css",)}
        js = ("academy/cloudinary_image.js",)
