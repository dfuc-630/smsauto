# sms/urls.py
from django.urls import path
from . import views

urlpatterns = [
    path('', views.create_sms, name='create_sms'),  # POST
    path('list/', views.get_all_sms, name='get_all_sms'),  # GET
    path('<str:sms_id>/', views.get_sms_by_id, name='get_sms_by_id'),  # GET
    path('<str:sms_id>/update/', views.update_sms, name='update_sms'),  # PATCH
    path('<str:sms_id>/delete/', views.delete_sms, name='delete_sms'),  # DELETE
    path('<str:sms_id>/retry/', views.retry_sms, name='retry_sms'),
]

# API Endpoints:
# POST   /sms/                    - Tạo SMS mới
# GET    /sms/list/               - Lấy danh sách SMS với pagination
# GET    /sms/{id}/               - Lấy SMS theo ID
# PATCH  /sms/{id}/update/        - Cập nhật SMS theo ID  
# DELETE /sms/{id}/delete/        - Xóa SMS theo ID