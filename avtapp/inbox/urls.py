from django.urls import path
from . import views

app_name = 'inbox'

urlpatterns = [
    # POST /inbox/ - Create new inbox
    path('', views.create_inbox, name='create_inbox'),
    
    # POST /inbox/fetch/ - Fetch from Python API
    path('fetch/', views.fetch_from_python, name='fetch_from_python'),
    
    # GET /inbox/ - Get inbox list with pagination
    path('list/', views.get_inbox_list, name='get_inbox_list'),
    
    path('count/', views.count_sms_from_python, name='get_inbox_list'),
    
    path('delete/', views.delete_last_sms_from_python, name='get_inbox_list'),
    
    # GET /inbox/<id>/ - Get inbox detail by id
    path('<int:inbox_id>/', views.get_inbox_detail, name='get_inbox_detail'),
    
    # PATCH /inbox/<id>/ - Update inbox by id
    path('<int:inbox_id>/update/', views.update_inbox, name='update_inbox'),
    
    # DELETE /inbox/<id>/ - Delete inbox by id
    path('<int:inbox_id>/delete/', views.delete_inbox, name='delete_inbox'),
]