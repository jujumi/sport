from django.contrib import admin

from .models import (
    ExportRecord,
    Formation,
    FormationAsset,
    FormationOverride,
    FormationSourceData,
    MasterTemplate,
)


@admin.register(MasterTemplate)
class MasterTemplateAdmin(admin.ModelAdmin):
    list_display = ("name", "is_active", "updated_at")
    list_editable = ("is_active",)


@admin.register(Formation)
class FormationAdmin(admin.ModelAdmin):
    list_display = ("name", "rncp_number", "status", "synced_from_sheet_at", "exported_at")
    list_filter = ("status",)
    search_fields = ("name", "rncp_number", "slug")
    prepopulated_fields = {"slug": ("name",)}


@admin.register(FormationSourceData)
class FormationSourceDataAdmin(admin.ModelAdmin):
    list_display = ("formation", "updated_at")


@admin.register(FormationOverride)
class FormationOverrideAdmin(admin.ModelAdmin):
    list_display = ("formation", "updated_at")


@admin.register(FormationAsset)
class FormationAssetAdmin(admin.ModelAdmin):
    list_display = ("formation", "asset_type", "updated_at")


@admin.register(ExportRecord)
class ExportRecordAdmin(admin.ModelAdmin):
    list_display = ("formation", "file_path", "created_at")
