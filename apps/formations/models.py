from django.db import models
from django.urls import reverse


class TimeStampedModel(models.Model):
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True


class MasterTemplate(TimeStampedModel):
    name = models.CharField(max_length=200, unique=True)
    is_active = models.BooleanField(default=False)
    page_definitions = models.JSONField(default=dict, blank=True)
    style_tokens = models.JSONField(default=dict, blank=True)

    class Meta:
        ordering = ("-is_active", "name")

    def __str__(self):
        return self.name

    @classmethod
    def get_active(cls):
        return cls.objects.filter(is_active=True).first()


class Formation(TimeStampedModel):
    class Status(models.TextChoices):
        TO_REVIEW = "a_relire", "À relire"
        ENRICHED = "enrichie", "Enrichie"
        READY = "prete", "Prête"
        EXPORTED = "exportee", "Exportée"

    name = models.CharField(max_length=255)
    slug = models.SlugField(max_length=255, unique=True)
    rncp_number = models.CharField(max_length=32, blank=True)
    status = models.CharField(max_length=32, choices=Status.choices, default=Status.TO_REVIEW)
    master_template = models.ForeignKey(
        MasterTemplate,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="formations",
    )
    synced_from_sheet_at = models.DateTimeField(null=True, blank=True)
    synced_from_rncp_at = models.DateTimeField(null=True, blank=True)
    exported_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ("name",)

    def __str__(self):
        return self.name

    def get_absolute_url(self):
        return reverse("formations:studio", args=[self.slug])

    @property
    def rncp_url(self):
        if not self.rncp_number:
            return ""
        return f"https://www.francecompetences.fr/recherche/rncp/{self.rncp_number}/"


class FormationSourceData(TimeStampedModel):
    formation = models.OneToOneField(Formation, on_delete=models.CASCADE, related_name="source_data")
    sheet_raw = models.JSONField(default=dict, blank=True)
    rncp_raw = models.JSONField(default=dict, blank=True)
    rncp_html_cache = models.TextField(blank=True)
    ai_drafts = models.JSONField(default=dict, blank=True)
    evaluation_blocks = models.JSONField(default=list, blank=True)

    def __str__(self):
        return f"Sources {self.formation.name}"


class FormationOverride(TimeStampedModel):
    formation = models.OneToOneField(Formation, on_delete=models.CASCADE, related_name="overrides")
    manual_overrides = models.JSONField(default=dict, blank=True)
    layout_overrides = models.JSONField(default=dict, blank=True)
    hidden_fields = models.JSONField(default=list, blank=True)
    locked_fields = models.JSONField(default=list, blank=True)

    def __str__(self):
        return f"Overrides {self.formation.name}"


class FormationAsset(TimeStampedModel):
    class AssetType(models.TextChoices):
        HERO = "hero", "Hero"
        LOGO = "logo", "Logo"
        GALLERY = "gallery", "Galerie"
        OTHER = "other", "Autre"

    formation = models.ForeignKey(Formation, on_delete=models.CASCADE, related_name="assets")
    asset_type = models.CharField(max_length=32, choices=AssetType.choices, default=AssetType.OTHER)
    file = models.ImageField(upload_to="formations/")
    alt = models.CharField(max_length=255, blank=True)
    crop = models.JSONField(default=dict, blank=True)

    def __str__(self):
        return f"{self.get_asset_type_display()} - {self.formation.name}"


class ExportRecord(TimeStampedModel):
    formation = models.ForeignKey(Formation, on_delete=models.CASCADE, related_name="exports")
    file_path = models.CharField(max_length=500)
    render_hash = models.CharField(max_length=128, blank=True)

    class Meta:
        ordering = ("-created_at",)

    def __str__(self):
        return f"Export {self.formation.name} - {self.created_at:%Y-%m-%d %H:%M}"
