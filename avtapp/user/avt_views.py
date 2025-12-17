from django.contrib.auth.models import Group, Permission
from django.http import JsonResponse

from django.views.decorators.csrf import csrf_exempt
from rest_framework.decorators import api_view, authentication_classes, permission_classes
# from employee.models import Employee
from avtutils.permissions import IsAuthenticated
from avtutils.authentication import SessionAuthentication, TokenAuthentication

@csrf_exempt
@api_view(['GET'])
@authentication_classes((SessionAuthentication, TokenAuthentication))
@permission_classes([IsAuthenticated])
def get_user_details(request):
    try:
        user = request.user
        roles = user.groups.values_list('name', flat=True)  # Fetch the user's roles (Groups)
        permission = user.get_all_permissions()
        all_roles = Group.objects.values_list('name', flat=True)
       # Attempt to retrieve employee by work_email, fallback to personal_email
        # employee = Employee.objects.filter(work_email=user.email).first() or Employee.objects.filter(personal_email=user.email).first()

        is_hod = True if 'role_hris_HOD' in roles else False
        
        user_data = {
            'id': user.id,
            # 'employee_id': employee.id if employee and employee.id else '',
            'username': user.username,
            'email': user.email,
            # 'hod_department': employee.department if is_hod and employee else '',
             # 'is_staff': user.is_staff,  # is a staff member
            'roles': list(roles),
            # 'all_roles': list(all_roles),
            # 'permission': list(permission)
        }
        
        return JsonResponse(user_data, status=200)
    
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)
