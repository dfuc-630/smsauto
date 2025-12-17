# urls.py
from django.urls import path
from . import views

app_name = 'campaign'

urlpatterns = [
    # Create campaign
    path('', views.create_campaign, name='create_campaign'),

    # Upload CSV/Excel and create campaign
    path('upload/', views.upload_campaign, name='upload_campaign'),

    # Send single SMS
    path('send-one/', views.send_single_sms, name='send_single_sms'),

    # Check balance
    path('check-balance/', views.check_balance, name='check_balance'),
    path('suggest/', views.suggest_create_campaign, name='suggest_create_campaign'),

    # Get campaigns (with pagination)
    path('list/', views.get_campaigns, name='get_campaigns'),

    # Get campaign by ID
    path('<str:campaign_id>/', views.get_campaign_by_id, name='get_campaign_by_id'),

    # Update campaign
    path('<str:campaign_id>/update/', views.update_campaign, name='update_campaign'),

    # Delete campaign
    path('<str:campaign_id>/delete/', views.delete_campaign, name='delete_campaign'),

    path('<str:campaign_id>/export/', views.export_campaign, name='export_campaign'),

    path('<str:campaign_id>/retry/', views.retry_campaign, name='retry_campaign'),

    path('<str:campaign_id>/cancel/', views.cancel_campaign, name='cancel_campaign'),
    
  
]