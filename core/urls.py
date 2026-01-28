from django.urls import path
from . import views

urlpatterns = [
    path('', views.home, name='home'),
    
    # Disease Detection
    path('disease-detection/', views.disease_detection, name='disease_detection'),
    path('disease-result/<int:analysis_id>/', views.disease_result, name='disease_result'),
    
    # Market Price
    path('market-price/', views.market_price, name='market_price'),
    path('price-result/<int:analysis_id>/', views.price_result, name='price_result'),
    
    # Crop Health
    path('crop-health/', views.crop_health, name='crop_health'),
    path('health-result/<int:analysis_id>/', views.health_result, name='health_result'),
    
    # History and Management
    path('history/', views.analysis_history, name='analysis_history'),
    path('delete-analysis/<int:analysis_id>/', views.delete_analysis, name='delete_analysis'),
    path('export-analysis/<int:analysis_id>/<str:format>/', views.export_analysis, name='export_analysis'),
    
    # API Endpoints
    path('api/detect-disease/', views.api_detect_disease, name='api_detect_disease'),
    path('api/get-price/', views.api_get_price, name='api_get_price'),
    path('api/get-health-report/', views.api_get_health_report, name='api_get_health_report'),
    path('api/commodity-suggestions/', views.api_commodity_suggestions, name='api_commodity_suggestions'),
]