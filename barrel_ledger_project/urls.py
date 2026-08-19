from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import path

urlpatterns = [
    path("admin/", admin.site.urls),
    # Your real app views (signup, collection, reviews) get added here later, e.g.:
    # path("", include("whiskeys.urls")),
]

if settings.DEBUG:
    # Serves uploaded whiskey/bottle images locally during development
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
