from django.urls import path

from . import views

urlpatterns = [
    path("banners/", views.PublicLiveBannersView.as_view(), name="public-banners"),
    path("admin/banners/", views.AdminBannerListCreateView.as_view(), name="admin-banners"),
    path("admin/banners/<int:pk>/", views.AdminBannerDetailView.as_view(), name="admin-banner-detail"),
    path("admin/offers/", views.AdminOfferListCreateView.as_view(), name="admin-offers"),
    path("admin/offers/<int:pk>/", views.AdminOfferDetailView.as_view(), name="admin-offer-detail"),
]
