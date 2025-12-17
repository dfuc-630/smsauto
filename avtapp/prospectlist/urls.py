# urls.py
from django.urls import path
from . import views

app_name = 'prospectlist'

urlpatterns = [
    path('save/', views.save_prospect_list, name='save_prospect_list'),
    path('search/', views.search_prospect_list, name='search_prospect_list'),
    path('delete/', views.delete_prospect_list, name='delete_prospect_list'),
    path('update/', views.update_prospect_list, name='update_prospect_list'),
    path('merge/', views.merge_prospect_list, name='merge_prospect_list'),

]