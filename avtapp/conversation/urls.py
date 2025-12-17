from django.urls import path
from . import views

app_name = 'conversation'

urlpatterns = [
    # POST /senders/ - Create new sender
    path('list/', views.get_conversations_list, name='conversations-list'),
    path('detail/', views.get_conversation_detail, name='conversation-detail'),

    # # GET /senders/ - Get sender list with pagination
    # path('list/', views.get_sender_list, name='get_sender_list'),
    
    # # GET /senders/<id>/ - Get sender detail by id
    # path('<int:sender_id>/', views.get_sender_detail, name='get_sender_detail'),
    
    # # PATCH /senders/<id>/ - Update sender by id
    # path('<int:sender_id>/update/', views.update_sender, name='update_sender'),
    
    # # DELETE /senders/<id>/ - Delete sender by id
    # path('<int:sender_id>/delete/', views.delete_sender, name='delete_sender'),
]