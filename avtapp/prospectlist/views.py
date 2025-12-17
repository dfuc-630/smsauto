from django.shortcuts import render
from rest_framework.decorators import api_view, authentication_classes, permission_classes
from avtutils.authentication import SessionAuthentication, TokenAuthentication
from avtutils.permissions import IsAuthenticated
from django.views.decorators.csrf import csrf_exempt
from avtapp.schema import schema
from avtutils.decorators import avt_permission_required
from django.http import JsonResponse
from .models import ProspectList
from django.core.paginator import Paginator, EmptyPage, PageNotAnInteger
from django.db.models import Q
import json, ast
from avtutils.smsauto_utils import normalize_id_list
save_prospect_list_schemas = {
    'properties': {
        'name' : 'name',
        'list_id': 'list_id',
        'description' : 'description',
    },
    'required': [],
    'bool_args': [],
    'int_args': [],
    'float_args': [],
}
@csrf_exempt
@schema(schema=save_prospect_list_schemas)
@api_view(['POST'])
@authentication_classes((SessionAuthentication, TokenAuthentication))
@permission_classes([IsAuthenticated])
def save_prospect_list(request, params):
    name = request.data.get("name")
    list_id = request.data.get("list_id")
    description = request.data.get("description")
    if not list_id or not name:
        return JsonResponse({"message": "Missing field name or list id"}, status=400)
    list_id = normalize_id_list(list_id)
    try:
        ProspectList.objects.create(
            name=name,
            contact_id_list=list_id,
            description=description,
        )
    except Exception as e:
        return JsonResponse({"message": "Save Prospect List Failed", "error": str(e)}, status=500)

    return JsonResponse({"message": "Save Prospect List Successfully"}, status=200)


search_prospect_list_schemas = {
    'properties': {
        'name' : 'name',
        'id': 'id',
        'description' : 'description',
        'page': 'page',
        'page_size': 'page_size',
    },
    'required': [],
    'bool_args': [],
    'int_args': [],
    'float_args': [],
}
@csrf_exempt
@schema(schema=search_prospect_list_schemas)
@api_view(['GET'])
@authentication_classes((SessionAuthentication, TokenAuthentication))
@permission_classes([IsAuthenticated])
def search_prospect_list(request, params):
    try:
        name = params.get("name") or None
        id = params.get("id") or None
        description = params.get("description") or None
        page = int(params.get("page", 1))
        page_size = int(params.get("page_size", 10))

        print("Params:", params)
        if page <= 0 or page_size <= 0:
            return JsonResponse({"message": "Invalid pagination parameters"}, status=400)

        queryset = ProspectList.objects.all().order_by("-id")

        if name:
            queryset = queryset.filter(name__icontains=name)
        if id:
            queryset = queryset.filter(id__icontains=id)
        if description:
            queryset = queryset.filter(description__icontains=description)

        total = queryset.count()

        # Phân trang
        paginator = Paginator(queryset, page_size)
        try:
            paged_data = paginator.page(page)
        except PageNotAnInteger:
            paged_data = paginator.page(1)
        except EmptyPage:
            paged_data = paginator.page(paginator.num_pages)

        results = [
            {
                "id": item.id,
                "name": item.name,
                "list_id": item.contact_id_list,
                "description": item.description,
            }
            for item in paged_data
        ]

        return JsonResponse({
            "message": "Search Prospect List Successfully",
            "total": total,
            "page": page,
            "page_size": page_size,
            "results": results
        }, status=200)

    except ValueError as ve:
        # Trường hợp ép kiểu thất bại (page hoặc page_size không phải số)
        return JsonResponse({"message": "Invalid input type", "error": str(ve)}, status=400)

    except Exception as e:
        # Lỗi không mong muốn (DB, runtime, v.v.)
        return JsonResponse({"message": "Search Prospect List Failed", "error": str(e)}, status=500)
    
delete_prospect_list_schemas = {
    'properties': {
        'id': 'id',
        'delete_ids':'delete_ids',
    },
    'required': [],
    'bool_args': [],
    'int_args': [],
    'float_args': [],
}
@csrf_exempt
@schema(schema=delete_prospect_list_schemas)
@api_view(['POST'])
@authentication_classes((SessionAuthentication, TokenAuthentication))
@permission_classes([IsAuthenticated])
def delete_prospect_list(request, params):
    id = params.get("id")
    delete_ids = params.get("delete_ids") or None

    if not id:
        return JsonResponse({"message": "Missing field id"}, status=400)

    print("Delete IDs:", delete_ids, "TYPE:", type(delete_ids))
    print("id:", id)

    try:
        prospect_list = ProspectList.objects.filter(id=id).first()
        if not prospect_list:
            return JsonResponse({"message": "Prospect List not found"}, status=404)

        # Nếu không truyền delete_ids → xóa toàn bộ
        if not delete_ids:
            prospect_list.delete()
            return JsonResponse({"message": "Delete Prospect List Successfully"}, status=200)

        # --- Parse delete_ids đúng cách ---
        ids_to_delete = normalize_id_list(delete_ids)

        print("IDs to delete parsed:", ids_to_delete)

        # --- Xử lý contact_id_list ---
        current_ids = normalize_id_list(prospect_list.contact_id_list)
        print("Current contact IDs:", current_ids)

        # --- Xóa các id ---
        updated_ids = [str(i) for i in current_ids if i not in ids_to_delete]
        prospect_list.contact_id_list = json.dumps(updated_ids)
        prospect_list.save()

        print("Updated contact_id_list:", updated_ids)

        return JsonResponse({"message": "Delete Prospect List Successfully"}, status=200)

    except Exception as e:
        import traceback
        print(traceback.format_exc())
        return JsonResponse({
            "message": "Delete Prospect List Failed",
            "error": str(e)
        }, status=500)

update_prospect_list_schemas = {
    'properties': {
        'id': 'id',
        'name' : 'name',
        'list_id': 'list_id',
        'description' : 'description',
    },
    'required': [],
    'bool_args': [],
    'int_args': [],
    'float_args': [],
}
@csrf_exempt
@schema(schema=update_prospect_list_schemas)
@api_view(['POST'])
@authentication_classes((SessionAuthentication, TokenAuthentication))
@permission_classes([IsAuthenticated])
def update_prospect_list(request, params):
    id = params.get("id") or None
    name = params.get("name") or None
    list_id = params.get("list_id") or None
    description = params.get("description") or None
    if not id:
        return JsonResponse({"message": "Missing field id"}, status=400)
    try:
        prospect_list = ProspectList.objects.get(id=id)
        if name:
            prospect_list.name = name
        if list_id:
            list_id = normalize_id_list(list_id)
            prospect_list.contact_id_list = list_id
        if description:
            prospect_list.description = description
        prospect_list.save()
    except ProspectList.DoesNotExist:
        return JsonResponse({"message": "Prospect List not found"}, status=404)
    except Exception as e:
        return JsonResponse({"message": "Update Prospect List Failed", "error": str(e)}, status=500)
    return JsonResponse({"message": "Update Prospect List Successfully"}, status=200)
    

merge_prospect_list_schemas = {
    'properties': {
        'id': 'id',
        'merge_list_id': 'merge_list_id',
    },
    'required': ['id'],
    'bool_args': [],
    'int_args': [],
    'float_args': [],
}
@csrf_exempt
@schema(schema=merge_prospect_list_schemas)
@api_view(['POST'])
# @authentication_classes((SessionAuthentication, TokenAuthentication))
# @permission_classes([IsAuthenticated])
def merge_prospect_list(request, params):
    id = params.get("id") or None
    merge_list_id = params.get("merge_list_id") or None
    if not id or not merge_list_id:
        return JsonResponse({"message": "Missing fields"}, status=400)
    try:
        prospect_list = ProspectList.objects.filter(id=id).first()
        merge_list_id = normalize_id_list(merge_list_id)
        current_ids = normalize_id_list(prospect_list.contact_id_list)
        for merge_id in merge_list_id:
            merge_prospect_list = ProspectList.objects.filter(id=merge_id).first()
            merge_ids = normalize_id_list(merge_prospect_list.contact_id_list)
            # Thêm các id từ merge_ids vào current_ids nếu chưa có
            for mid in merge_ids:
                if mid not in current_ids:
                    current_ids.append(mid)
        prospect_list.contact_id_list = current_ids
        prospect_list.save()
    except ProspectList.DoesNotExist:
        return JsonResponse({"message": "Prospect List not found"}, status=404)
    except Exception as e:
        return JsonResponse({"message": "Merge Prospect List Failed", "error": str(e)}, status=500)
    return JsonResponse({"message": "Merge Prospect List Successfully"}, status=200)