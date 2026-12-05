"""Form widgets used by the academy admin."""
from django import forms


class RichTextWidget(forms.Textarea):
    """A small, dependency-free rich-text editor for admin text areas.

    The original textarea stays in the form so a submission still works without
    JavaScript; the bundled script layers a formatting toolbar and a
    contenteditable surface on top and copies the HTML back into the textarea.
    """

    def __init__(self, attrs=None):
        merged = {
            "rows": 16,
            "class": "vLargeTextField",
            "data-richtext": "true",
        }
        if attrs:
            merged.update(attrs)
        super().__init__(merged)

    class Media:
        css = {"all": ("academy/richtext.css",)}
        js = ("academy/richtext.js",)
