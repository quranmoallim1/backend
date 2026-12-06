"""Staff admin panel (Django's built-in) at /admin/.

The academy app holds every model, so the stock admin would drop ~35 tables into
one long list. Instead, we regroup the index/sidebar into task-focused sections
(Users, Courses, Admissions, Reports, Feedback, Finance, Website/SEO, System)
and give each model a useful list view, filters, search and form layout.
"""
from django import forms
from django.contrib import admin, messages
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.contrib.auth.forms import ReadOnlyPasswordHashField
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import PermissionDenied
from django.core.validators import FileExtensionValidator
from django.http import HttpResponseRedirect
from django.shortcuts import render, reverse
from django.urls import path

from .widgets import CKEditorWidget, CloudinaryImageWidget
from .landing_page_import import apply_import, parse_import_document, plan_import
from .models import (
    AccountRequest,
    Admission,
    Assignment,
    Attempt,
    Booking,
    Cert,
    ClassRequest,
    ClassSlot,
    Complaint,
    Course,
    DashboardGuideProgress,
    Faq,
    Invoice,
    LandingPage,
    Lesson,
    Material,
    Message,
    NewsItem,
    Notification,
    Package,
    PackageSlot,
    Page,
    PasswordReset,
    Payroll,
    Quiz,
    Review,
    SiteSettings,
    Slot,
    StartupSetup,
    Step,
    TeacherInterest,
    TeacherProfile,
    TeacherProfileChange,
    User,
)


# ------------------------------------------------------------------ branding

admin.site.site_header = "Quran Moallim"
admin.site.site_title = "Quran Moallim Admin"
admin.site.index_title = "Manage the academy"
admin.site.site_url = "https://quranmoallim.online/"
admin.site.empty_value_display = "—"


class BaseAdmin(admin.ModelAdmin):
    """Shared niceties for every model screen."""

    list_per_page = 40
    save_on_top = True
    list_select_related = False


# --------------------------------------------------------------- user forms

class AcademyUserCreationForm(forms.ModelForm):
    """Create a login with a hashed password (the built-in form assumes a
    `username` field, which this project does not use)."""

    password1 = forms.CharField(label="Password", strip=False, widget=forms.PasswordInput)
    password2 = forms.CharField(label="Confirm password", strip=False, widget=forms.PasswordInput)

    class Meta:
        model = User
        fields = ("email", "name", "phone", "role")

    def clean_password2(self):
        p1 = self.cleaned_data.get("password1")
        p2 = self.cleaned_data.get("password2")
        if p1 and p2 and p1 != p2:
            raise forms.ValidationError("The two password fields did not match.")
        if p2:
            validate_password(p2, self.instance)
        return p2

    def save(self, commit=True):
        user = super().save(commit=False)
        user.set_password(self.cleaned_data["password1"])
        if commit:
            user.save()
        return user


class AcademyUserChangeForm(forms.ModelForm):
    password = ReadOnlyPasswordHashField(
        label="Password",
        help_text="Passwords are hashed. Use the 'change password' link above to set a new one.",
    )

    class Meta:
        model = User
        fields = "__all__"


# ------------------------------------------------------------ users & people

@admin.register(User)
class UserAdmin(BaseUserAdmin):
    form = AcademyUserChangeForm
    add_form = AcademyUserCreationForm
    list_display = ("name", "email", "role", "phone", "is_active", "is_staff", "created_at")
    list_filter = ("role", "is_active", "is_staff", "groups")
    search_fields = ("name", "email", "phone")
    ordering = ("-created_at",)
    date_hierarchy = "created_at"
    list_per_page = 40
    save_on_top = True
    autocomplete_fields = ("parent",)
    filter_horizontal = ("groups", "user_permissions")
    readonly_fields = ("created_at", "last_login")
    fieldsets = (
        (None, {"fields": ("email", "password")}),
        ("Profile", {"fields": ("name", "phone", "role", "parent",
                                "profile_image_url", "profile_image_visible")}),
        ("Permissions", {"fields": ("is_active", "is_staff", "is_superuser",
                                    "groups", "user_permissions")}),
        ("Dates", {"fields": ("last_login", "created_at")}),
    )
    add_fieldsets = (
        (None, {"classes": ("wide",), "fields": (
            "email", "name", "phone", "role", "password1", "password2")}),
    )


@admin.register(TeacherProfile)
class TeacherProfileAdmin(BaseAdmin):
    list_display = ("name", "user", "gender", "spec", "course_list", "active")
    list_filter = ("active", "gender")
    search_fields = ("name", "user__name", "user__email", "spec", "subjects", "edu")
    autocomplete_fields = ("user",)
    filter_horizontal = ("courses",)
    list_select_related = ("user",)
    fieldsets = (
        (None, {"fields": ("user", "name", "gender", "active")}),
        ("Background", {"fields": ("spec", "exp", "edu", "lang", "tag", "subjects")}),
        ("Courses", {"fields": ("courses",)}),
    )

    @admin.display(description="Courses")
    def course_list(self, obj):
        return ", ".join(c.name for c in obj.courses.all()) or "—"

    def save_related(self, request, form, formsets, change):
        had = set(form.instance.courses.values_list("pk", flat=True))
        super().save_related(request, form, formsets, change)
        now = set(form.instance.courses.values_list("pk", flat=True))
        if now != had:
            form.instance.active = bool(now)
            form.instance.save(update_fields=["active"])


@admin.register(TeacherProfileChange)
class TeacherProfileChangeAdmin(BaseAdmin):
    list_display = ("name", "user", "status", "created_at", "decided_at")
    list_filter = ("status", "created_at")
    search_fields = ("name", "user__name", "user__email", "spec")
    autocomplete_fields = ("user",)
    date_hierarchy = "created_at"
    readonly_fields = ("created_at",)


@admin.register(AccountRequest)
class AccountRequestAdmin(BaseAdmin):
    list_display = ("name", "email", "role", "status", "login_email", "created_at")
    list_filter = ("role", "status", "created_at")
    search_fields = ("name", "email", "phone", "note")
    date_hierarchy = "created_at"
    readonly_fields = ("created_at", "decided_at")


# ---------------------------------------------------------- courses & content

@admin.register(Course)
class CourseAdmin(BaseAdmin):
    list_display = ("name", "level", "dur", "class_duration_min", "days_per_week", "fee", "active", "slug")
    list_filter = ("active", "level")
    search_fields = ("name", "slug", "desc")
    prepopulated_fields = {"slug": ("name",)}
    fieldsets = (
        (None, {"fields": ("name", "slug", "tagline", "desc", "level", "dur",
                           "class_duration_min", "days_per_week", "fee", "image_url", "active")}),
        ("Course page content", {"fields": ("overview", "outcomes")}),
        ("SEO", {"fields": ("meta_title", "meta_description")}),
    )


@admin.register(Package)
class PackageAdmin(BaseAdmin):
    list_display = ("name", "course", "price", "days", "class_len", "popular", "active")
    list_filter = ("active", "popular", "course")
    search_fields = ("name", "slug", "subjects")
    prepopulated_fields = {"slug": ("name",)}
    autocomplete_fields = ("course",)
    list_select_related = ("course",)
    fieldsets = (
        (None, {"fields": ("name", "slug", "course", "price", "active", "popular")}),
        ("Schedule & delivery", {"fields": ("days", "class_len", "duration_min",
                                            "lock_period_days")}),
        ("Included", {"fields": ("subjects", "reports", "support")}),
    )


@admin.register(PackageSlot)
class PackageSlotAdmin(BaseAdmin):
    list_display = ("package", "label", "weekday", "start_time", "duration_min",
                    "teacher_name", "active", "order")
    list_filter = ("active", "weekday", "package")
    search_fields = ("package__name", "label", "teacher_name", "start_time")
    autocomplete_fields = ("package", "teacher")
    list_select_related = ("package", "teacher")
    ordering = ("package", "order", "weekday")
    list_editable = ("active", "order")


@admin.register(Material)
class MaterialAdmin(BaseAdmin):
    list_display = ("title", "kind", "course", "by", "created_at")
    list_filter = ("kind", "created_at")
    search_fields = ("title", "course", "body", "by")
    date_hierarchy = "created_at"


# ------------------------------------------------------- admissions & classes

@admin.register(Admission)
class AdmissionAdmin(BaseAdmin):
    list_display = ("code", "user", "course", "package", "paid", "access_status", "created_at")
    list_filter = ("paid", "access_status", "gender", "created_at")
    search_fields = ("code", "user__name", "user__email", "phone", "email", "course")
    autocomplete_fields = ("user", "parent", "package")
    list_select_related = ("user", "package")
    date_hierarchy = "created_at"
    readonly_fields = ("created_at",)
    fieldsets = (
        (None, {"fields": ("code", "user", "parent", "parent_name", "phone",
                           "email", "age", "gender")}),
        ("Enrollment", {"fields": ("course", "package", "package_mode",
                                   "package_snapshot", "custom_slots", "teacher", "slot")}),
        ("Payment & access", {"fields": ("paid", "access_status", "lock_started_at",
                                         "lock_until", "suspended_at", "terminated_at",
                                         "access_notice_key")}),
        ("Progress", {"fields": ("sabaq", "sabqi", "manzil", "attendance", "notes",
                                 "quiz_title", "quiz_score", "quiz_total", "quiz_at")}),
        ("Record", {"fields": ("created_at",)}),
    )


@admin.register(Booking)
class BookingAdmin(BaseAdmin):
    list_display = ("ref", "name", "phone", "course", "status", "lesson_start", "created_at")
    list_filter = ("status", "created_at")
    search_fields = ("ref", "name", "phone", "course", "lesson_teacher")
    autocomplete_fields = ("lesson",)
    list_select_related = ("lesson",)
    date_hierarchy = "created_at"


@admin.register(ClassRequest)
class ClassRequestAdmin(BaseAdmin):
    list_display = ("id", "student", "course", "package", "status",
                    "assigned_teacher", "created_at")
    list_filter = ("status", "package_mode", "preference", "created_at")
    search_fields = ("id", "student__name", "student__email", "course", "preferred_teacher")
    autocomplete_fields = ("student", "admission", "package", "selected_slot",
                           "assigned_teacher", "lesson")
    list_select_related = ("student", "admission", "package", "assigned_teacher")
    date_hierarchy = "created_at"
    readonly_fields = ("created_at",)
    fieldsets = (
        ("Student", {"fields": ("student", "admission", "course", "package",
                                "duration_min", "package_mode")}),
        ("Preferences", {"fields": ("preference", "preferred_teacher", "note",
                                    "timetable", "package_snapshot")}),
        ("Scheduling", {"fields": ("selected_slot", "assigned_teacher", "lesson",
                                   "rejected_teachers", "schedule_horizon_days",
                                   "schedule_generated_until", "lock_until",
                                   "lock_notified", "student_notified")}),
        ("Status", {"fields": ("status", "created_at", "expires_at", "decided_at")}),
    )


@admin.register(ClassSlot)
class ClassSlotAdmin(BaseAdmin):
    list_display = ("id", "request", "start_time", "weekdays", "duration_min", "rank", "created_at")
    list_filter = ("weekday", "created_at")
    search_fields = ("request__id", "request__student__name", "request__student__email")
    autocomplete_fields = ("request",)
    list_select_related = ("request",)
    date_hierarchy = "created_at"
    readonly_fields = ("created_at",)


@admin.register(TeacherInterest)
class TeacherInterestAdmin(BaseAdmin):
    list_display = ("teacher", "slot", "status", "created_at")
    list_filter = ("status", "created_at")
    search_fields = ("teacher__name", "teacher__email", "note")
    autocomplete_fields = ("slot", "teacher")
    list_select_related = ("slot", "teacher")
    date_hierarchy = "created_at"
    readonly_fields = ("created_at",)


@admin.register(Lesson)
class LessonAdmin(BaseAdmin):
    list_display = ("title", "course", "teacher_name", "student_code", "starts_at",
                    "status", "duration_min")
    list_filter = ("status", "lesson_type", "auto", "course", "created_at")
    search_fields = ("title", "room", "course", "teacher_name", "student_code",
                     "teacher__name", "teacher__email")
    autocomplete_fields = ("teacher", "admission")
    list_select_related = ("teacher", "admission")
    date_hierarchy = "starts_at"
    readonly_fields = ("created_at", "t_in", "s_in")
    fieldsets = (
        ("Schedule", {"fields": ("title", "lesson_type", "course", "teacher",
                                 "teacher_name", "student_code", "student_uid",
                                 "starts_at", "duration_min", "status", "room",
                                 "seats", "auto", "source")}),
        ("Attendance", {"fields": ("roster", "attended", "t_in", "s_in")}),
        ("Class report", {"fields": ("progress_report", "homework_detail", "teacher_remarks")}),
        ("Links", {"fields": ("admission", "trial_booking", "series_key",
                              "series_index", "note", "created_at")}),
    )


# --------------------------------------------------------- quizzes & records

@admin.register(Quiz)
class QuizAdmin(BaseAdmin):
    list_display = ("title", "course", "active", "sent_at", "created_at")
    list_filter = ("active", "created_at")
    search_fields = ("title", "course", "by")
    date_hierarchy = "created_at"


@admin.register(Attempt)
class AttemptAdmin(BaseAdmin):
    list_display = ("quiz", "user", "score", "total", "created_at")
    list_filter = ("created_at",)
    search_fields = ("quiz__title", "user__name", "user__email", "student_code")
    autocomplete_fields = ("quiz", "user")
    list_select_related = ("quiz", "user")
    date_hierarchy = "created_at"


@admin.register(Assignment)
class AssignmentAdmin(BaseAdmin):
    list_display = ("title", "student_code", "status", "grade", "due_ts", "created_at")
    list_filter = ("status", "created_at")
    search_fields = ("title", "student_code", "desc", "by")
    date_hierarchy = "created_at"


@admin.register(Cert)
class CertAdmin(BaseAdmin):
    list_display = ("code", "user", "course", "teacher", "created_at")
    search_fields = ("code", "user__name", "user__email", "student_code", "course")
    autocomplete_fields = ("user",)
    list_select_related = ("user",)
    date_hierarchy = "created_at"


# ---------------------------------------------------- messages & complaints

@admin.register(Message)
class MessageAdmin(BaseAdmin):
    list_display = ("sender", "recipient", "short_text", "read", "created_at")
    list_filter = ("read", "created_at")
    search_fields = ("sender__name", "sender__email", "recipient__name",
                     "recipient__email", "text")
    autocomplete_fields = ("sender", "recipient")
    list_select_related = ("sender", "recipient")
    date_hierarchy = "created_at"
    readonly_fields = ("created_at",)

    @admin.display(description="Message")
    def short_text(self, obj):
        return (obj.text[:70] + "…") if len(obj.text) > 70 else obj.text


@admin.register(Notification)
class NotificationAdmin(BaseAdmin):
    list_display = ("user", "kind", "text", "read", "created_at")
    list_filter = ("kind", "read", "created_at")
    search_fields = ("user__name", "user__email", "text")
    autocomplete_fields = ("user",)
    list_select_related = ("user",)
    date_hierarchy = "created_at"
    readonly_fields = ("created_at",)


@admin.register(Complaint)
class ComplaintAdmin(BaseAdmin):
    list_display = ("kind", "from_user", "against", "status", "created_at")
    list_filter = ("kind", "status", "created_at")
    search_fields = ("from_user__name", "from_user__email", "against__name",
                     "against__email", "text", "reply")
    autocomplete_fields = ("from_user", "against")
    list_select_related = ("from_user", "against")
    date_hierarchy = "created_at"
    readonly_fields = ("created_at",)


# ------------------------------------------------------------ fees & payroll

@admin.register(Invoice)
class InvoiceAdmin(BaseAdmin):
    list_display = ("ref", "student", "title", "amount", "status", "due_ts",
                    "paid_at", "created_at")
    list_filter = ("status", "method", "admission", "created_at")
    search_fields = ("ref", "student__name", "student__email", "student_code", "title")
    autocomplete_fields = ("student", "package")
    list_select_related = ("student", "package")
    date_hierarchy = "created_at"
    readonly_fields = ("created_at",)


@admin.register(Payroll)
class PayrollAdmin(BaseAdmin):
    list_display = ("teacher", "period", "amount", "status", "paid_at", "created_at")
    list_filter = ("status", "period", "created_at")
    search_fields = ("teacher__name", "teacher__email", "period", "note")
    autocomplete_fields = ("teacher",)
    list_select_related = ("teacher",)
    date_hierarchy = "created_at"
    readonly_fields = ("created_at",)


# ------------------------------------------------------------ website & SEO

@admin.register(SiteSettings)
class SiteSettingsAdmin(BaseAdmin):
    fieldsets = (
        ("Contact & social", {"fields": ("whatsapp", "display_phone", "contact_email",
                                         "address", "facebook", "youtube", "instagram",
                                         "tiktok")}),
        ("Brand & logos", {"fields": ("brand", "tagline", "logo_url", "logo_dark_url",
                                      "logo_light_with_text_url", "logo_dark_with_text_url",
                                      "favicon_url")}),
        ("Home hero", {"fields": ("hero_title", "hero_highlight", "hero_sub", "hero_badges")}),
        ("Home content", {"fields": ("news_label", "footer_note", "home_sections")}),
        ("Fees & trial", {"fields": ("admission_fee", "admission_waived",
                                     "family_discount_pct", "family_discount_min_kids",
                                     "trial_days", "trial_confirm_hours")}),
        ("Public figures", {"fields": ("kpi_students", "kpi_teachers",
                                       "kpi_rating", "kpi_countries")}),
    )

    def has_add_permission(self, request):
        return not SiteSettings.objects.exists()

    def has_delete_permission(self, request, obj=None):
        return False

    def changelist_view(self, request, extra_context=None):
        # There is only one settings row; open it directly.
        if not request.GET.get("all"):
            obj = SiteSettings.objects.first()
            if obj:
                return HttpResponseRedirect(
                    reverse("admin:academy_sitesettings_change", args=[obj.pk])
                )
        return super().changelist_view(request, extra_context=extra_context)


class LandingPageAdminForm(forms.ModelForm):
    class Meta:
        model = LandingPage
        fields = "__all__"
        widgets = {
            "body": CKEditorWidget(attrs={"rows": 18}),
            "custom_css": forms.Textarea(attrs={"rows": 12, "spellcheck": "false"}),
            "image_url": CloudinaryImageWidget(),
        }
        labels = {"image_url": "Featured image"}


@admin.register(LandingPage)
class LandingPageAdmin(BaseAdmin):
    form = LandingPageAdminForm
    list_display = ("title", "slug", "active", "order", "updated_at")
    list_filter = ("active",)
    search_fields = ("title", "slug", "body", "keywords")
    prepopulated_fields = {"slug": ("title",)}
    date_hierarchy = "updated_at"
    list_editable = ("active", "order")
    change_list_template = "admin/academy/landingpage/change_list.html"
    actions = ("publish_selected", "unpublish_selected")
    fieldsets = (
        (None, {"fields": ("title", "slug", "tagline", "image_url", "active", "order")}),
        ("Page content", {
            "fields": ("body",),
            "description": (
                "HTML source editing: enabled. "
                "Plain text can be pasted or typed directly. "
                "JavaScript inside body: kept disabled (automatically stripped). "
                "Choose a featured image to upload it to Cloudinary; the URL is saved automatically. "
                "Links and buttons: enabled — use the toolbar links button."
            ),
        }),
        ("Custom CSS", {
            "fields": ("custom_css",),
            "description": (
                "Optional styles are rendered only on this landing page. "
                "Prefix selectors with .landing-page-content to limit them to the page content."
            ),
        }),
        ("SEO", {
            "fields": ("meta_title", "meta_description", "keywords"),
            "description": "Title: up to 70 characters. Description: up to 160. "
                           "Keywords: comma-separated phrases.",
        }),
    )

    def get_urls(self):
        urls = [
            path(
                "import/",
                self.admin_site.admin_view(self.import_view),
                name="academy_landingpage_import",
            ),
        ]
        return urls + super().get_urls()

    def import_view(self, request):
        if not (
            self.has_add_permission(request)
            or self.has_change_permission(request)
        ):
            raise PermissionDenied

        form = LandingPageImportForm(request.POST or None, request.FILES or None)
        preview = None
        raw_json = ""
        publish_override = "json"

        if request.method == "POST" and form.is_valid():
            raw_json = form.cleaned_data["raw_json"]
            publish_override = form.cleaned_data["publish_override"]
            try:
                records = parse_import_document(raw_json, publish_override)
                preview = plan_import(records)
            except ValueError as exc:
                form.add_error(None, str(exc))
            else:
                if request.POST.get("confirm") == "1":
                    if (
                        any(row["existing"] for row in preview)
                        and not self.has_change_permission(request)
                    ):
                        raise PermissionDenied
                    if (
                        any(not row["existing"] for row in preview)
                        and not self.has_add_permission(request)
                    ):
                        raise PermissionDenied
                    imported, warnings = apply_import(preview)
                    self.message_user(
                        request,
                        "Imported %d landing page(s)." % imported,
                        level=messages.SUCCESS,
                    )
                    for warning in warnings:
                        self.message_user(request, warning, level=messages.WARNING)
                    return HttpResponseRedirect(
                        reverse("admin:academy_landingpage_changelist")
                    )
                elif request.POST.get("confirm") == "0":
                    pass
                else:
                    form.add_error(None, "Review the preview before confirming the import.")
                    preview = None

        context = {
            **self.admin_site.each_context(request),
            "opts": self.model._meta,
            "title": "Import landing pages",
            "form": form,
            "preview": preview,
            "raw_json": raw_json,
            "publish_override": publish_override,
            "media": form.media,
        }
        return render(request, "admin/academy/landingpage/import.html", context)

    @admin.action(description="Publish selected landing pages")
    def publish_selected(self, request, queryset):
        count = queryset.update(active=True)
        self.message_user(request, "Published %d landing page(s)." % count, messages.SUCCESS)

    @admin.action(description="Unpublish selected landing pages")
    def unpublish_selected(self, request, queryset):
        count = queryset.update(active=False)
        self.message_user(request, "Unpublished %d landing page(s)." % count, messages.SUCCESS)


class LandingPageImportForm(forms.Form):
    json_text = forms.CharField(
        label="JSON",
        required=False,
        widget=forms.Textarea(attrs={"rows": 18, "spellcheck": "false"}),
    )
    json_file = forms.FileField(
        label="Upload .json file",
        required=False,
        widget=forms.ClearableFileInput(attrs={"accept": ".json,application/json"}),
        validators=[FileExtensionValidator(["json"])],
    )
    publish_override = forms.ChoiceField(
        label="Publish override",
        choices=(
            ("json", "Use each JSON is_published value"),
            ("published", "Force published"),
            ("unpublished", "Force unpublished"),
        ),
        required=True,
    )

    def clean(self):
        cleaned = super().clean()
        json_text = cleaned.get("json_text", "")
        json_file = cleaned.get("json_file")
        if json_text.strip() and json_file:
            raise forms.ValidationError("Use either the JSON textarea or a .json file, not both.")
        if json_file:
            try:
                raw_json = json_file.read().decode("utf-8-sig")
            except UnicodeDecodeError as exc:
                raise forms.ValidationError("The uploaded file must be UTF-8 encoded JSON.") from exc
        else:
            raw_json = json_text
        if not raw_json.strip():
            raise forms.ValidationError("Paste JSON or choose a .json file.")
        cleaned["raw_json"] = raw_json
        return cleaned


@admin.register(Page)
class PageAdmin(BaseAdmin):
    list_display = ("title", "slug", "custom", "attachment_url")
    list_filter = ("custom", "slug")
    search_fields = ("title", "slug", "body")


@admin.register(Faq)
class FaqAdmin(BaseAdmin):
    list_display = ("q", "active", "order")
    list_filter = ("active",)
    search_fields = ("q", "a")
    list_editable = ("active", "order")


@admin.register(Review)
class ReviewAdmin(BaseAdmin):
    list_display = ("name", "stars", "active", "created_at")
    list_filter = ("active", "stars", "created_at")
    search_fields = ("name", "text")
    date_hierarchy = "created_at"
    list_editable = ("active",)


@admin.register(NewsItem)
class NewsItemAdmin(BaseAdmin):
    list_display = ("title", "active", "order")
    list_filter = ("active",)
    search_fields = ("title", "detail")
    list_editable = ("active", "order")


@admin.register(Step)
class StepAdmin(BaseAdmin):
    list_display = ("text", "active", "order")
    list_filter = ("active",)
    search_fields = ("text",)
    list_editable = ("active", "order")


@admin.register(Slot)
class SlotAdmin(BaseAdmin):
    list_display = ("label", "active", "order")
    list_filter = ("active",)
    search_fields = ("label",)
    list_editable = ("active", "order")


# ------------------------------------------------------------------- system

@admin.register(PasswordReset)
class PasswordResetAdmin(BaseAdmin):
    list_display = ("user", "used", "attempts", "expires_at", "created_at")
    list_filter = ("used", "created_at")
    search_fields = ("user__name", "user__email", "code")
    autocomplete_fields = ("user",)
    list_select_related = ("user",)
    date_hierarchy = "created_at"
    readonly_fields = ("user", "code", "expires_at", "used", "attempts", "created_at")

    def has_add_permission(self, request):
        return False


@admin.register(StartupSetup)
class StartupSetupAdmin(BaseAdmin):
    list_display = ("status", "current_step", "completed_at", "updated_at")
    readonly_fields = ("status", "current_step", "completed_steps", "data",
                       "cleanup_history", "completed_at", "updated_at")

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(DashboardGuideProgress)
class DashboardGuideProgressAdmin(BaseAdmin):
    list_display = ("user", "completed", "dismissed", "updated_at")
    list_filter = ("completed", "dismissed")
    search_fields = ("user__name", "user__email")
    autocomplete_fields = ("user",)
    list_select_related = ("user",)


# ------------------------------------------------- grouped admin navigation
#
# Every model lives in the `academy` app, so we re-bucket the admin's app list
# into readable sections. This affects both the admin index and the sidebar.
# Model dicts come from Django already permission-filtered; we only reorder and
# relabel them, so permissions keep working exactly as before.

ADMIN_GROUPS = [
    ("Users & People", "people", [
        "User", "Group", "Token", "TeacherProfile", "TeacherProfileChange",
        "AccountRequest",
    ]),
    ("Courses & Packages", "courses", [
        "Course", "Package", "PackageSlot", "Material",
    ]),
    ("Admissions & Classes", "classes", [
        "Admission", "Booking", "ClassRequest", "ClassSlot", "TeacherInterest", "Lesson",
    ]),
    ("Quizzes & Reports", "reports", [
        "Quiz", "Attempt", "Assignment", "Cert",
    ]),
    ("Messages & Feedback", "feedback", [
        "Message", "Notification", "Complaint",
    ]),
    ("Fees & Payroll", "finance", [
        "Invoice", "Payroll",
    ]),
    ("Website & SEO", "website", [
        "SiteSettings", "LandingPage", "Page", "Faq", "Review", "NewsItem", "Step", "Slot",
    ]),
    ("System", "system", [
        "PasswordReset", "StartupSetup", "DashboardGuideProgress",
    ]),
]

MODEL_LABELS = {
    "User": "Users (students / teachers / parents)",
    "Group": "Permission groups",
    "Token": "API tokens",
    "TeacherProfile": "Teacher profiles",
    "TeacherProfileChange": "Teacher profile changes",
    "AccountRequest": "Account requests",
    "Course": "Courses",
    "Package": "Packages",
    "PackageSlot": "Package timetable slots",
    "Material": "Class materials",
    "Admission": "Admissions (students)",
    "Booking": "Trial bookings",
    "ClassRequest": "Class requests",
    "ClassSlot": "Requested class times",
    "TeacherInterest": "Teacher slot interests",
    "Lesson": "Lessons & reports",
    "Quiz": "Quizzes",
    "Attempt": "Quiz attempts",
    "Assignment": "Assignments",
    "Cert": "Certificates",
    "Message": "Messages",
    "Notification": "Notifications",
    "Complaint": "Complaints",
    "Invoice": "Student invoices",
    "Payroll": "Teacher payroll",
    "SiteSettings": "Site settings",
    "LandingPage": "SEO landing pages",
    "Page": "Legal pages",
    "Faq": "FAQs",
    "Review": "Testimonials",
    "NewsItem": "News items",
    "Step": "How-it-works steps",
    "Slot": "Home trial slots",
    "PasswordReset": "Password reset codes",
    "StartupSetup": "Startup setup",
    "DashboardGuideProgress": "Dashboard guide progress",
}

_original_get_app_list = admin.site.get_app_list


def _grouped_app_list(request, app_label=None):
    app_list = _original_get_app_list(request, app_label)
    if app_label:
        # The per-app index page keeps the normal behaviour; our sections link
        # straight to model changelists instead.
        return app_list

    models_by_name = {}
    for app in app_list:
        for model in app.get("models", []):
            models_by_name[model["object_name"]] = model

    sections = []
    placed = set()
    for title, key, names in ADMIN_GROUPS:
        section_models = []
        for name in names:
            model = models_by_name.get(name)
            if not model:
                continue
            row = dict(model)
            row["name"] = MODEL_LABELS.get(name, row["name"])
            section_models.append(row)
            placed.add(name)
        if not section_models:
            continue
        sections.append({
            "name": title,
            "app_label": key,
            "app_url": section_models[0].get("admin_url") or reverse("admin:index"),
            "has_module_perms": True,
            "models": section_models,
        })

    leftovers = []
    for name, model in models_by_name.items():
        if name in placed:
            continue
        row = dict(model)
        row["name"] = MODEL_LABELS.get(name, row["name"])
        leftovers.append(row)
    if leftovers:
        leftovers.sort(key=lambda row: row["name"].lower())
        sections.append({
            "name": "Other",
            "app_label": "other",
            "app_url": leftovers[0].get("admin_url") or reverse("admin:index"),
            "has_module_perms": True,
            "models": leftovers,
        })

    return sections


admin.site.get_app_list = _grouped_app_list
