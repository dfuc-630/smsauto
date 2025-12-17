# urls.py
from django.urls import path
from . import views

app_name = 'contact'

urlpatterns = [
    # Create contact
    path('import/', views.import_contact, name='create_contact'),
    path('search/', views.search_customer, name='search_customer'),
    path('create/', views.create_customer, name='create_customer'),
    path("<int:id>/update/", views.update_customer, name="update_customer"),
    path("<int:id>/delete/", views.delete_customer, name="delete_customer"),
    path('export/', views.export_contact, name='export_contact'),
    path('bulksearch/', views.bulk_search_customer, name='bulk_search_customer'),
    path('filtersave/', views.filter_save_prospect_list, name='filter_save_prospect_list'),

    # path('list/', views.list_customer, name='list_customer'),

    # Upload CSV/Excel and create contact
    # path('import/', views.upload_contact, name='upload_contact'),
    
    # # Send single SMS
    # path('send-one/', views.send_single_sms, name='send_single_sms'),
    
    # # Check balance
    # path('check-balance/', views.check_balance, name='check_balance'),
    
    # # Get contacts (with pagination)
    # path('list/', views.get_contacts, name='get_contacts'),
    
    # # Get contact by ID
    # path('<str:contact_id>/', views.get_contact_by_id, name='get_contact_by_id'),
    
    # # Update contact
    # path('<str:contact_id>/update/', views.update_contact, name='update_contact'),
    
    # # Delete contact
    # path('<str:contact_id>/delete/', views.delete_contact, name='delete_contact'),
]