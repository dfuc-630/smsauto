import json
from django.shortcuts import render
from django.views.decorators.csrf import csrf_exempt
from django.http import JsonResponse
from django.core.paginator import Paginator
from rest_framework.decorators import api_view
from rest_framework.exceptions import ValidationError
from rest_framework import status
from avtapp.utils import get_page
from prospectlist.models import ProspectList
from avtapp.schema import schema
import ast
from django.db import transaction
from django.core.paginator import Paginator
from django.db.models import Count
import openpyxl
from openpyxl.utils import get_column_letter
from django.http import HttpResponse
from django.utils.timezone import is_aware
import uuid
import logging
from django.db import transaction, IntegrityError
import phonenumbers
from phonenumbers import carrier
from avtutils.utils import save_upstream_files
from .models import Contact, ContactFile
from apputils.telecom import detect_carrier, normalize_phone, denormalize_phone, TeleCarrier
from .utils import parse_apartment_code

logger = logging.getLogger(__name__)
# Hàm check sau thay bằng hàm của Minh
def detect_carrier(phone_number: str) -> str:
    # Chuẩn hóa số điện thoại
    phone_number = phone_number.strip().replace(" ", "")
    if phone_number.startswith("0"):
        phone_number = "+84" + phone_number[1:]
    elif not phone_number.startswith("+"):
        # Nếu không có + thì mặc định coi là Việt Nam
        phone_number = "+84" + phone_number
    try:
        parsed_number = phonenumbers.parse(phone_number, None)
        name = carrier.name_for_number(parsed_number, "en")
        return name if name else "Không xác định"
    except Exception:
        return "Không xác định"
@csrf_exempt
@api_view(['POST'])
##@authentication_classes((SessionAuthentication, TokenAuthentication))
def import_contact(request):
    try:
        file = request.FILES['file']

        contact_file, _ = ContactFile.objects.get_or_create(
            upload_file=save_upstream_files(file, 'contact', None),
            owner=None,
            defaults=dict(file_name=file.name)
        )

        file_path = contact_file.upload_file.file.path

        saved = 0
        skipped = 0
        failed = 0

        contacts_to_create = []

        with open(file_path, newline='', encoding='utf-8-sig') as csvfile:
            reader = csv.DictReader(csvfile)

            required_fields = ['Mã Căn', 'Liên hệ CSH', 'SDT']
            if not all(f in reader.fieldnames for f in required_fields):
                contact_file.error = "File CSV không đúng định dạng"
                contact_file.save(update_fields=['error'])
                return JsonResponse(
                    {"success": False, "error": "File CSV không đúng định dạng"},
                    status=400
                )

            for row in reader:
                try:
                    apartment_code = row['Mã Căn'].strip()
                    name = row['Liên hệ CSH'].strip()
                    phone = row['SDT'].strip()

                    if not apartment_code or not name or not phone:
                        failed += 1
                        continue

                    # Check trùng
                    exists = Contact.objects.filter(
                        owner=None,
                        phone=phone,
                        apartment_code=apartment_code
                    ).exists()

                    if exists:
                        skipped += 1
                        continue
                    building, floor, house_address = parse_apartment_code(apartment_code)
                    contacts_to_create.append(
                        Contact(
                            owner=None,
                            name=name,
                            phone=phone,
                            carrier=detect_carrier(normalize_phone(phone)),
                            apartment_code=apartment_code,
                            building=building,
                            floor=floor,
                            house_address=house_address
                        )
                    )
                    saved += 1

                except Exception:
                    failed += 1

        # Bulk create để nhanh
        with transaction.atomic():
            Contact.objects.bulk_create(contacts_to_create, ignore_conflicts=True)

        contact_file.processed = True
        contact_file.save(update_fields=['processed'])

        return JsonResponse({
            "message": f"Import successful {contact_file.file_name}",
            "result": {
                "saved_contacts": saved,
                "skipped_contacts": skipped,
                "failed_contacts": failed
            }
        }, status=200)

    except KeyError:
        return JsonResponse(
            {"success": False, "error": "Không tìm thấy file trong request"},
            status=400
        )
    except Exception as e:
        logger.exception(e)
        return JsonResponse(
            {"success": False, "error": f"Lỗi khi xử lý: {str(e)}"},
            status=500
        )

create_customer_schemas = {
    'properties': {
        'name': 'name',
        'phone': 'phone',
        'house_address': 'house_address',
        'floor': 'floor',
        'building': 'building',
    },
    'required': ['phone', 'name'],
    'bool_args': [],
    'int_args': [],
    'float_args': [],
}
@csrf_exempt
@schema(schema=create_customer_schemas)
@api_view(['POST'])
##@authentication_classes((SessionAuthentication, TokenAuthentication))
def create_customer(request, params):
    name = params.get("name")
    phone = params.get("phone")
    house_address = params.get("house_address")
    floor = params.get("floor")
    building = params.get("building")
    if not name or not phone:
        print("name:", name)
        print("phone:", phone)
        return JsonResponse({
            "message": "Thiếu thông tin bắt buộc: name, phone"
        }, status=400)
    # Kiểm tra trùng số điện thoại
    if Contact.objects.filter(phone=phone).exists():
        return JsonResponse({
            "message": "Số điện thoại đã tồn tại"
        }, status=400)
    try:
        contact = Contact.objects.create(
            name=name,
            phone=phone,
            house_address=house_address,
            floor=floor,
            building=building,
            carrier=detect_carrier(phone)
        )
        return JsonResponse({
            "message": "Tạo khách hàng thành công",
            "result": {
                "id": contact.id,
                "name": contact.name,
                "phone": contact.phone,
                "house_address": contact.house_address,
                "floor": contact.floor,
                "building": contact.building,
                "carrier": contact.carrier,
                "created_at": contact.created_at,
                "updated_at": contact.updated_at,
            }
        }, status=201)
    except Exception as e:
        return JsonResponse({
            "message": f"Lỗi khi tạo khách hàng: {str(e)}"
        }, status=500)
update_customer_schemas = {
    'properties': {
        'name': 'name',
        'phone': 'phone',
        'house_address': 'house_address',
        'floor': 'floor',
        'building': 'building',
    },
    'required': [],
    'bool_args': [],
    'int_args': [],
    'float_args': [],
}
@csrf_exempt
@schema(schema=update_customer_schemas)
@api_view(['POST'])
##@authentication_classes((SessionAuthentication, TokenAuthentication))
def update_customer(request, id, params):
    try:
        contact = Contact.objects.filter(id=id).first()
        if not contact:
            return JsonResponse({"message": "Khách hàng không tồn tại"}, status=404)
        # Lấy dữ liệu từ request.POST hoặc request.data (DRF)
        name = params.get("name", contact.name)
        phone = params.get("phone", contact.phone)
        house_address = params.get("house_address", contact.house_address)
        floor = params.get("floor", contact.floor)
        building = params.get("building", contact.building)
        # Kiểm tra trùng số điện thoại (ngoại trừ chính contact đang update)
        if Contact.objects.exclude(id=contact.id).filter(phone=phone).exists():
            return JsonResponse({"message": "Số điện thoại đã tồn tại"}, status=400)
        # Cập nhật dữ liệu
        contact.name = name
        contact.phone = phone
        contact.house_address = house_address
        contact.floor = floor
        contact.building = building
        contact.save()
        return JsonResponse({
            "message": "Cập nhật khách hàng thành công",
            "result": {
                "id": contact.id,
                "name": contact.name,
                "phone": contact.phone,
                "house_address": contact.house_address,
                "floor": contact.floor,
                "building": contact.building,
                "created_at": contact.created_at,
                "updated_at": contact.updated_at,
            }
        }, status=200)
    except Exception as e:
        return JsonResponse({
            "message": f"Lỗi khi cập nhật khách hàng: {str(e)}"
        }, status=500)
@csrf_exempt
@api_view(['DELETE'])
##@authentication_classes((SessionAuthentication, TokenAuthentication))
def delete_customer(request, id):
    try:
        contact = Contact.objects.filter(id=id).first()
        if not contact:
            return JsonResponse({"message": "Khách hàng không tồn tại"}, status=404)
        contact.delete()
        return JsonResponse({
            "message": "Xóa khách hàng thành công",
            "id": id
        }, status=200)
    except Exception as e:
        return JsonResponse({
            "message": f"Lỗi khi xóa khách hàng: {str(e)}"
        }, status=500)
def fetch_customers(params):
    """Hàm helper để build queryset và meta"""
    filters = {}
    if params.get("id"):
        filters["id"] = params["id"]
    if params.get("user_id"):
        filters["user_id"] = params["user_id"]
    if params.get("name"):
        filters["name__icontains"] = params["name"]
    if params.get("phone"):
        filters["phone__icontains"] = params["phone"]
    if params.get("carrier"):
        filters["carrier__icontains"] = params["carrier"]
    if params.get("house_address"):
        filters["house_address"] = str(params["house_address"])
    if params.get("floor"):
        filters["floor"] = str(params["floor"])
    if params.get("building"):
        filters["building__iexact"] = str(params["building"])
    if params.get("created_at"):
        filters["created_at__date"] = params["created_at"]
    if params.get("updated_at"):
        filters["updated_at__date"] = params["updated_at"]
    queryset = Contact.objects.filter(**filters).order_by("-created_at")
    return queryset
@csrf_exempt
@api_view(['GET'])
##@authentication_classes((SessionAuthentication, TokenAuthentication))
def search_customer(request):
    try:
        current_page = int(request.GET.get("current", 1))
        page_size = int(request.GET.get("page_size", 10))
        queryset = fetch_customers(request.GET)
        # Pagination
        paginator = Paginator(queryset, page_size)
        page_obj = paginator.get_page(current_page)
        # Serialize
        # todo use standard get object list from AVT utils
        result = list(page_obj.object_list.values(
            "id", "owner_id", "name", "phone", "carrier",
            "house_address", "floor", "building",
            "created_at", "updated_at"
        ))
        # Aggregates
        aggregates = queryset.aggregate(
            total_house=Count("house_address", distinct=True),
            total_phone=Count("phone", distinct=True),
            total_building=Count("building", distinct=False),
        )
        # todo separate API to 1. Get List + 2. Get Sum, ...
        response_data = {
            "message": "Search customer thành công",
            "meta": {
                "current": current_page,
                "page_size": page_size,
                "pages": paginator.num_pages,
                "total": paginator.count,
                "total_house": aggregates["total_house"],
                "total_phone": aggregates["total_phone"],
                "total_building": aggregates["total_building"]
            },
            "results": result
        }
        return JsonResponse(response_data, status=200, safe=False)
    except ValueError:
        return JsonResponse({"error": "Invalid pagination parameters"}, status=400)
    except Exception as e:
        return JsonResponse({"error": str(e)}, status=500)
import csv
@csrf_exempt
@api_view(['GET'])
##@authentication_classes((SessionAuthentication, TokenAuthentication))
def export_contact(request):
    print("đang chạy code xuất CSV")
    try:
        queryset = fetch_customers(request.GET)
        # Lấy mỗi phone, loại bỏ null
        rows = list(
            queryset.values_list("phone", flat=True).exclude(phone__isnull=True)
        )
        # Loại bỏ trùng lặp phone
        rows = list(dict.fromkeys(rows))  # giữ thứ tự, loại bỏ trùng lặp
        # Tạo response CSV
        response = HttpResponse(content_type="text/csv")
        response["Content-Disposition"] = 'attachment; filename="contacts.csv"'
        writer = csv.writer(response)
        if not rows:
            writer.writerow(["No data found"])
        else:
            # Header
            writer.writerow(["phone"])
            # Ghi từng số điện thoại
            for phone in rows:
                writer.writerow([phone])
        return response
    except Exception as e:
        return JsonResponse({"error": str(e)}, status=500)
bulk_search_customer_schemas = {
    'properties': {
        'list_contact_id': 'list_contact_id',
        'id': 'id',
        'per_page': 'per_page',
        'page': 'page',
    },
    'required': [],
    'bool_args': [],
    'int_args': [],
    'float_args': [],
}
@csrf_exempt
@schema(schema=bulk_search_customer_schemas)
@api_view(['GET'])
##@authentication_classes((SessionAuthentication, TokenAuthentication))
def bulk_search_customer(request, params):
    list_contact_id = params.get("list_contact_id", [])
    id = params.get("id", None)
    per_page = params.get("per_page", 25)
    page_num = params.get("page", 1)
    # Nếu là chuỗi (ví dụ "[51157, 51125, 51113]" hoặc "51157,51125,51113")
    if isinstance(list_contact_id, str):
        try:
            list_contact_id = json.loads(list_contact_id)
        except json.JSONDecodeError:
            list_contact_id = [int(x) for x in list_contact_id.split(",") if x.strip().isdigit()]
    if not list_contact_id and not id:
        return JsonResponse({
            "message": "Thiếu thông tin bắt buộc: list_contact_id hoặc id"
        }, status=400)
    # print("Đã parse list_contact_id:", list_contact_id)
    # print("id:", id)
    try:
        if list_contact_id:
            queryset = Contact.objects.filter(id__in=list_contact_id).order_by("-created_at")
        elif id:
            prospect_list = ProspectList.objects.filter(id=id).first()
            if not prospect_list:
                return JsonResponse({"message": "Prospect List không tồn tại"}, status=404)
            raw_contact_ids = prospect_list.contact_id_list
            # print("contact_id_list Prospect List found:", raw_contact_ids)
            # print("TYPE of contact_id_list:", type(raw_contact_ids))
            contact_ids = []
            try:
                if isinstance(raw_contact_ids, list):
                    # Trường hợp là list thực sự
                    contact_ids = [int(i) for i in raw_contact_ids if str(i).isdigit()]
                elif isinstance(raw_contact_ids, str):
                    # Nếu là chuỗi JSON hoặc chuỗi Python literal dạng "['1','2','3']"
                    raw_str = raw_contact_ids.strip()
                    if raw_str.startswith("[") and raw_str.endswith("]"):
                        try:
                            contact_ids = [int(i) for i in ast.literal_eval(raw_str) if str(i).isdigit()]
                        except Exception as inner_err:
                            print("literal_eval failed:", inner_err)
                            # fallback: tách theo dấu phẩy
                            contact_ids = [int(x) for x in raw_str.replace("[", "").replace("]", "").split(",") if
                                           x.strip().strip("'\"").isdigit()]
                    else:
                        # Chuỗi thường: "1,2,3"
                        contact_ids = [int(i) for i in raw_contact_ids.split(",") if i.strip().isdigit()]
                else:
                    contact_ids = []
            except Exception as parse_error:
                print("Lỗi khi parse contact_id_list:", parse_error)
                contact_ids = []
            # print("Parsed contact IDs from Prospect List:", contact_ids)
            queryset = Contact.objects.filter(id__in=contact_ids).order_by("-created_at")
        # Chuyển queryset thành list dict
        result = list(queryset.values(
            "id", "owner_id", "name", "phone", "carrier",
            "house_address", "floor", "building",
            "created_at", "updated_at"
        ))
        # Áp dụng phân trang
        page = get_page(result, per_page, page_num)
        return JsonResponse({
            "message": "Bulk search customer thành công",
            "pagination": {
                "total": len(result),
                "per_page": int(per_page),
                "current_page": page.number,
                "total_pages": page.paginator.num_pages,
                "has_next": page.has_next(),
                "has_previous": page.has_previous(),
            },
            "result": list(page.object_list)
        }, status=200)
    except Exception as e:
        import traceback
        print(traceback.format_exc())  # giúp debug dễ hơn
        return JsonResponse({
            "message": f"Lỗi khi bulk search khách hàng: {str(e)}"
        }, status=500)
filter_save_prospect_list_schemas = {
    'properties': {
        'carrier': 'carrier',
        'house_address': 'house_address',
        'floor': 'floor',
        'building': 'building',
        'name': 'name',
        'description': 'description',
        'phone': 'phone',
    },
    'required': ['name'],
    'bool_args': [],
    'int_args': [],
    'float_args': [],
}
@csrf_exempt
@schema(schema=filter_save_prospect_list_schemas)
@api_view(['POST'])
##@authentication_classes((SessionAuthentication, TokenAuthentication))
def filter_save_prospect_list(request, params):
    try:
        name = params.get("name") or None
        description = params.get("description") or None
        filter_params = params.copy()
        filter_params.pop("name", None)
        filter_params.pop("description", None)
        queryset = fetch_customers(filter_params)
        # print("Filtered queryset:", queryset)
        contact_ids = list(queryset.values_list("id", flat=True))
        if not contact_ids:
            return JsonResponse({"message": "No contacts found with the given filters"}, status=404)
        # print("Filtered contact IDs:", contact_ids)
        try:
            ProspectList.objects.create(
                name=name,
                contact_id_list=contact_ids,
                description=description,
            )
        except Exception as e:
            return JsonResponse({"message": "Save Prospect List Failed", "error": str(e)}, status=500)
        return JsonResponse({"message": "Save Prospect List Successfully"}, status=200)
    except Exception as e:
        return JsonResponse({"message": "Error occurred", "error": str(e)}, status=500)