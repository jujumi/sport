from django.urls import path

from . import views

app_name = "formations"

urlpatterns = [
    path("", views.home, name="home"),
    path("catalogue/", views.catalog, name="catalog"),
    path("catalogue/sync-sheet/", views.sync_sheet_view, name="sync-sheet"),
    path("master/", views.master_studio, name="master"),
    path("formations/<slug:slug>/", views.studio, name="studio"),
    path("formations/<slug:slug>/sync-rncp/", views.sync_rncp_view, name="sync-rncp"),
    path("formations/<slug:slug>/generate-ai/", views.generate_ai_view, name="generate-ai"),
    path("formations/<slug:slug>/document/", views.document_preview, name="document"),
    path("formations/<slug:slug>/export/", views.export_pdf, name="export"),
]
