"""Validation and persistence helpers for the LandingPage admin JSON importer."""
import base64
import binascii
import json
import logging
from urllib.parse import urlsplit

from django.core.exceptions import ValidationError
from django.core.validators import validate_slug
from django.db import transaction
from django.utils.text import slugify

from .models import LandingPage

logger = logging.getLogger(__name__)

IMPORT_FIELDS = {
    "title",
    "slug",
    "tagline",
    "body",
    "meta_title",
    "meta_description",
    "keywords",
    "image_base64",
    "image_url",
    "is_published",
}
STRING_LIMITS = {
    "title": 160,
    "slug": 80,
    "tagline": 200,
    "meta_title": 70,
    "meta_description": 160,
}
PUBLISH_OVERRIDES = {"json", "published", "unpublished"}


def parse_import_document(raw_json, publish_override="json"):
    """Parse a JSON object or list of objects into validated import records."""
    if publish_override not in PUBLISH_OVERRIDES:
        raise ValueError("Choose a valid publish override.")
    try:
        document = json.loads(raw_json)
    except (TypeError, ValueError) as exc:
        raise ValueError("Enter valid JSON.") from exc

    records = document if isinstance(document, list) else [document]
    if not records:
        raise ValueError("The JSON list must contain at least one landing page.")

    parsed = []
    for index, record in enumerate(records, start=1):
        prefix = "Item %d" % index
        if not isinstance(record, dict):
            raise ValueError("%s must be a JSON object." % prefix)

        unknown = set(record) - IMPORT_FIELDS
        if unknown:
            raise ValueError(
                "%s has unsupported field(s): %s."
                % (prefix, ", ".join(sorted(unknown)))
            )
        if not isinstance(record.get("title"), str) or not record["title"].strip():
            raise ValueError("%s requires a non-empty title." % prefix)

        item = {"title": record["title"].strip()}
        for field, limit in STRING_LIMITS.items():
            if field == "title" or field not in record:
                continue
            value = record[field]
            if not isinstance(value, str):
                raise ValueError("%s field '%s' must be a string." % (prefix, field))
            value = value.strip()
            if len(value) > limit:
                raise ValueError(
                    "%s field '%s' must be at most %d characters."
                    % (prefix, field, limit)
                )
            item[field] = value
        if "slug" in item and item["slug"]:
            try:
                validate_slug(item["slug"])
            except ValidationError as exc:
                raise ValueError("%s field 'slug' is not a valid slug." % prefix) from exc

        if "body" in record:
            if not isinstance(record["body"], str):
                raise ValueError("%s field 'body' must be a string." % prefix)
            item["body"] = record["body"]

        if "keywords" in record:
            keywords = record["keywords"]
            if not isinstance(keywords, list) or any(
                not isinstance(keyword, str) or not keyword.strip()
                for keyword in keywords
            ):
                raise ValueError("%s field 'keywords' must be an array of non-empty strings." % prefix)
            item["keywords"] = ", ".join(keyword.strip() for keyword in keywords)
            if len(item["keywords"]) > 255:
                raise ValueError("%s keywords exceed the model's 255-character limit." % prefix)

        if "is_published" in record:
            if type(record["is_published"]) is not bool:
                raise ValueError("%s field 'is_published' must be true or false." % prefix)
            item["is_published"] = record["is_published"]

        if "image_url" in record and "image_base64" in record:
            raise ValueError("%s may include image_url or image_base64, not both." % prefix)
        if "image_url" in record:
            image_url = record["image_url"]
            if not isinstance(image_url, str):
                raise ValueError("%s field 'image_url' must be a string." % prefix)
            image_url = image_url.strip()
            if image_url:
                parts = urlsplit(image_url)
                if parts.scheme != "https" or not parts.netloc:
                    raise ValueError("%s field 'image_url' must be an HTTPS URL." % prefix)
            item["image_url"] = image_url
        if "image_base64" in record:
            image_data = record["image_base64"]
            if not isinstance(image_data, str):
                raise ValueError("%s field 'image_base64' must be a data URL." % prefix)
            header, separator, encoded = image_data.partition(",")
            if (
                not separator
                or not header.lower().startswith("data:image/")
                or not header.lower().endswith(";base64")
                or not encoded
            ):
                raise ValueError("%s field 'image_base64' must be an image base64 data URL." % prefix)
            try:
                decoded_image = base64.b64decode(encoded, validate=True)
            except (binascii.Error, ValueError) as exc:
                raise ValueError("%s field 'image_base64' is not valid base64." % prefix) from exc
            if not decoded_image:
                raise ValueError("%s field 'image_base64' cannot be empty." % prefix)
            item["image_base64"] = image_data

        item["publish_override"] = publish_override
        parsed.append(item)
    return parsed


def plan_import(records):
    """Resolve upserts and unique slugs without changing any database rows."""
    reserved_slugs = set()
    plan = []
    for item in records:
        base_slug = item.get("slug") or slugify(item["title"]) or "landing-page"
        base_slug = base_slug[:80].rstrip("-") or "landing-page"
        slug = base_slug
        if slug in reserved_slugs:
            suffix = 2
            while True:
                suffix_text = "-%d" % suffix
                slug = "%s%s" % (base_slug[:80 - len(suffix_text)].rstrip("-"), suffix_text)
                if (
                    slug not in reserved_slugs
                    and not LandingPage.objects.filter(slug=slug).exists()
                ):
                    break
                suffix += 1

        existing = LandingPage.objects.filter(slug=slug).first()
        reserved_slugs.add(slug)
        if item["publish_override"] == "published":
            is_published = True
        elif item["publish_override"] == "unpublished":
            is_published = False
        elif "is_published" in item:
            is_published = item["is_published"]
        else:
            is_published = existing.active if existing else True

        plan.append({
            "item": item,
            "slug": slug,
            "existing": existing,
            "is_published": is_published,
        })
    return plan


def apply_import(plan):
    """Upload optional images and persist all import records."""
    prepared = []
    warnings = []
    for row in plan:
        item = row["item"]
        values = {
            key: item[key]
            for key in ("title", "tagline", "body", "meta_title", "meta_description", "keywords", "image_url")
            if key in item
        }
        values["active"] = row["is_published"]
        if "image_base64" in item:
            try:
                import cloudinary.uploader

                result = cloudinary.uploader.upload(item["image_base64"])
                image_url = result.get("secure_url")
                image_parts = urlsplit(image_url or "")
                if image_parts.scheme != "https" or not image_parts.netloc:
                    raise ValueError("Cloudinary did not return an HTTPS secure URL.")
                values["image_url"] = image_url
            except Exception:
                logger.exception("Cloudinary upload failed for landing page '%s'.", item["title"])
                values["image_url"] = ""
                warnings.append(
                    "Image upload failed for '%s'; the page was saved without an image."
                    % item["title"]
                )
        prepared.append((row["slug"], values))

    with transaction.atomic():
        for slug, values in prepared:
            LandingPage.objects.update_or_create(slug=slug, defaults=values)
    return len(prepared), warnings
