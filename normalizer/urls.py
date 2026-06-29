from django.urls import path
from . import views

app_name = 'normalizer'

urlpatterns = [
    path('', views.index, name='index'),
    path('process/', views.process_input, name='process_input'),
    path('product/<str:identifier>/', views.product_detail, name='product_detail'),
    path('store/<str:identifier>/', views.store_products, name='store_products'),
    path('store/<str:store_name>/all/', views.store_all_products, name='store_all_products'),
    path('search/<path:query>/', views.search_products, name='search_products'),
    path('normalize/<str:item_id>/', views.normalize_for_tiktok, name='normalize_for_tiktok'),
]