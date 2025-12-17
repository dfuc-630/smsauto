from django.urls import path
from . import views

app_name = 'dashboard'

urlpatterns = [
    # POST /senders/ - Create new sender
    path('list/', views.dashboard_view, name='dashboard-list'),
    path('week/', views.dashboard_week_view, name='dashboard-week-list'),
    path('phonenumber/', views.dashboard_phonenumber_view, name='dashboard-phonenumber-list'),  
    # # GET /senders/ - Get sender list with pagination
    # path('list/', views.get_sender_list, name='get_sender_list'),
    
    # # GET /senders/<id>/ - Get sender detail by id
    # path('<int:sender_id>/', views.get_sender_detail, name='get_sender_detail'),
    
    # # PATCH /senders/<id>/ - Update sender by id
    # path('<int:sender_id>/update/', views.update_sender, name='update_sender'),
    
    # # DELETE /senders/<id>/ - Delete sender by id
    # path('<int:sender_id>/delete/', views.delete_sender, name='delete_sender'),
]