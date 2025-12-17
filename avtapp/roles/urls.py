from django.urls import path
from . import views

app_name = 'roles'

urlpatterns = [
    # POST /roles/ - Create new role
    path('', views.create_role, name='create_role'),
    
    # GET /roles/ - Get role list with pagination
    path('list/', views.get_role_list, name='get_role_list'),
    
    # GET /roles/<id>/ - Get role detail by id
    path('<int:role_id>/', views.get_role_detail, name='get_role_detail'),
    
    # PATCH /roles/<id>/ - Update role by id
    path('<int:role_id>/update/', views.update_role, name='update_role'),
    
    # DELETE /roles/<id>/ - Delete role by id
    path('<int:role_id>/delete/', views.delete_role, name='delete_role'),
]