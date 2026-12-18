from django.conf import settings
from django.urls import include, path
from drf_spectacular.views import SpectacularAPIView, SpectacularRedocView, SpectacularSwaggerView
from rest_framework.routers import SimpleRouter

from clinic import views

router = SimpleRouter()
router.register("patients", views.Patients)
router.register("doctors", views.Doctors)
urlpatterns = [
    path("api/", include(router.urls)),
    path("api/auth/register/", views.Registration.as_view()),
    path("api/auth/login/", views.SignIn.as_view()),
    path("api/auth/token/refresh/", views.Refresh.as_view()),
    path("api/auth/logout/", views.SignOut.as_view()),
    path("api/mappings/", views.Assignments.as_view()),
    path("api/mappings/<int:id>/", views.AssignmentDetail.as_view()),
    path("health/", views.Health.as_view()),
    path("ready/", views.Ready.as_view()),
]
if settings.DEV or settings.RENDER_DEMO:
    urlpatterns += [
        path("api/schema/", SpectacularAPIView.as_view(), name="schema"),
        path("api/docs/", SpectacularSwaggerView.as_view(url_name="schema")),
        path("api/redoc/", SpectacularRedocView.as_view(url_name="schema")),
    ]
