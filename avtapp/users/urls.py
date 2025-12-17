# users/urls.py
from django.urls import path
from . import views

urlpatterns = [
    # User CRUD operations
    path('', views.create_user, name='create_user'),  # POST
    path('list/', views.get_all_users, name='get_all_users'),  # GET
    path('<str:user_id>/', views.get_user_by_id, name='get_user_by_id'),  # GET
    path('<str:user_id>/update/', views.update_user, name='update_user'),  # PATCH
    path('<str:user_id>/delete/', views.delete_user, name='delete_user'),  # DELETE
    
    # Registration endpoint
    path('register/', views.register_user, name='register_user'),  # POST
]

# API Endpoints:
# POST   /users/                    - Tạo user mới (admin)
# POST   /users/register/           - Đăng ký user mới (public)
# GET    /users/list/               - Lấy danh sách users với pagination
# GET    /users/{id}/               - Lấy user theo ID
# PATCH  /users/{id}/update/        - Cập nhật user theo ID  
# DELETE /users/{id}/delete/        - Xóa user theo ID