# Thêm vào file services.py hiện tại

import csv
from django.http import JsonResponse
import pandas as pd
import requests
import re
import threading
import time
from io import StringIO, BytesIO
from django.conf import settings
from django.utils import timezone
from .models import Contact
from django.http import JsonResponse
import logging
import os
logger = logging.getLogger(__name__)


class ContactDataService:
    """Service để xử lý dữ liệu liên hệ từ file Excel/CSV"""

    REQUIRED_COLUMNS = ['apartment_code', 'contact_name', 'phone_number']
    
    # Mapping cột mới
    COLUMN_MAPPINGS = {
        'apartment_code': ['mã căn', 'ma can', 'apartment_code', 'apartment', 'căn hộ', 'can ho'],
        'contact_name': ['liên hệ csh', 'lien he csh', 'contact_name', 'tên', 'ten', 'name', 'họ tên', 'ho ten'],
        'phone_number': ['sdt', 'số điện thoại', 'so dien thoai', 'phone', 'phone_number', 'điện thoại', 'dien thoai']
    }

    @staticmethod
    def find_column_mapping(columns):
        """Tìm mapping giữa các cột trong file và các cột chuẩn"""
        column_map = {}
        
        print(f"Columns in file: {columns}")  # Debug log
        
        for standard_col, possible_names in ContactDataService.COLUMN_MAPPINGS.items():
            for file_col in columns:
                file_col_normalized = str(file_col).lower().strip()
                
                for possible_name in possible_names:
                    possible_name_normalized = possible_name.lower().strip()
                    
                    # So sánh chính xác hoặc chứa chuỗi con
                    if (file_col_normalized == possible_name_normalized or 
                        possible_name_normalized in file_col_normalized):
                        column_map[standard_col] = file_col
                        print(f"Mapped {standard_col} -> {file_col}")  # Debug log
                        break
                
                if standard_col in column_map:
                    break
        
        print(f"Final column_map: {column_map}")  # Debug log
        return column_map

    @staticmethod
    def parse_apartment_code(apartment_code):
        """
        Phân tích mã căn thành tòa nhà, tầng và số nhà
        Đọc từ phải sang trái: 2 số đầu tiên là số nhà
        Chữ cái đầu tiên từ trái sang phải là tòa nhà
        Còn lại là tầng
        
        Ví dụ: A1205 -> Tòa: A, Tầng: 12, Số nhà: 05
        """
        if not apartment_code or not isinstance(apartment_code, str):
            return None, None, None
        
        apartment_code = apartment_code.strip().upper()
        
        # Tìm chữ cái đầu tiên từ trái sang phải (tòa nhà)
        building = None
        for i, char in enumerate(apartment_code):
            if char.isalpha():
                building = char
                remaining = apartment_code[i+1:]
                break
        
        if not building or not remaining:
            return None, None, None
        
        # Lấy 2 số cuối làm số nhà (đọc từ phải sang trái)
        if len(remaining) >= 2:
            house_number = remaining[-2:]  # 2 ký tự cuối
            floor = remaining[:-2] if len(remaining) > 2 else ""
        else:
            house_number = remaining
            floor = ""
        
        # Loại bỏ số 0 ở đầu của tầng và số nhà (nếu có)
        if floor:
            floor = str(int(floor)) if floor.isdigit() else floor
        if house_number:
            house_number = str(int(house_number)) if house_number.isdigit() else house_number
        
        return building, floor, house_number

    @staticmethod
    def normalize_phone_contact(phone):
        """Chuẩn hóa số điện thoại"""
        if not phone:
            return ""
        
        # Loại bỏ tất cả ký tự không phải số
        phone = re.sub(r'[^\d]', '', str(phone))
        
        # Loại bỏ mã quốc gia +84 hoặc 84 ở đầu
        if phone.startswith('84'):
            phone = '0' + phone[2:]
        elif phone.startswith('+84'):
            phone = '0' + phone[3:]
        if phone and not phone.startswith('0'):
            phone = '0' + phone
        return phone

    @staticmethod
    def is_valid_contact_phone(phone):
        """Kiểm tra số điện thoại hợp lệ"""
        if not phone:
            return False
        
        # Số điện thoại Việt Nam: 10-11 số, bắt đầu bằng 0
        phone_pattern = r'^0[3-9]\d{8,9}$'
        return bool(re.match(phone_pattern, phone))

    @staticmethod
    def extract_multiple_phones(phone_string):
        """
        Tách nhiều số điện thoại từ một chuỗi
        Hỗ trợ các ký tự phân cách: dấu phẩy, chấm phẩy, dấu gạch ngang, khoảng trắng
        
        Args:
            phone_string (str): Chuỗi chứa một hoặc nhiều số điện thoại
            
        Returns:
            list: Danh sách các số điện thoại đã được chuẩn hóa và hợp lệ
        """
        if not phone_string:
            return []
        
        phone_string = str(phone_string).strip()
        
        # Các pattern phân cách phổ biến
        separators = [',', ';', '-', '/', '|', '&', '+', '\n', '\t']
        
        # Thay thế tất cả các separator thành dấu phẩy
        for separator in separators:
            phone_string = phone_string.replace(separator, ',')
        
        # Tách bằng dấu phẩy và khoảng trắng
        phone_parts = []
        for part in phone_string.split(','):
            # Tiếp tục tách bằng khoảng trắng nếu có nhiều số trong một part
            sub_parts = re.split(r'\s+', part.strip())
            phone_parts.extend(sub_parts)
        
        # Làm sạch và chuẩn hóa từng số điện thoại
        valid_phones = []
        for phone_part in phone_parts:
            phone_part = phone_part.strip()
            if not phone_part:
                continue
                
            # Chuẩn hóa số điện thoại
            normalized_phone = ContactDataService.normalize_phone_contact(phone_part)
            
            # Kiểm tra tính hợp lệ
            if ContactDataService.is_valid_contact_phone(normalized_phone):
                # Tránh trùng lặp
                if normalized_phone not in valid_phones:
                    valid_phones.append(normalized_phone)
            else:
                print(f"Invalid phone found and skipped: {phone_part} -> {normalized_phone}")
        
        return valid_phones

    @staticmethod
    def _handle_merged_cells(df):
        """
        Xử lý các ô bị merge trong DataFrame
        Forward fill các giá trị NaN/None với giá trị cuối cùng không null
        """
        # Tạo bản copy để không ảnh hưởng đến DataFrame gốc
        df_filled = df.copy()
        
        # Forward fill cho tất cả các cột để xử lý merged cells
        # Method 'ffill' sẽ điền các giá trị null bằng giá trị không null cuối cùng
        for column in df_filled.columns:
            # Chỉ forward fill nếu có ít nhất một giá trị không null
            if not df_filled[column].isna().all():
                df_filled[column] = df_filled[column].ffill()
        
        return df_filled

    @staticmethod
    def _clean_merged_dataframe(df):
        """
        Làm sạch DataFrame sau khi xử lý merged cells
        Loại bỏ các dòng trống hoặc chỉ có giá trị trùng lặp
        """
        # Loại bỏ các dòng hoàn toàn trống
        df_cleaned = df.dropna(how='all')
        
        # Reset index sau khi drop
        df_cleaned = df_cleaned.reset_index(drop=True)
        
        return df_cleaned

    @staticmethod
    def _detect_header_row(df, max_rows_to_check=10):
        """
        Tự động phát hiện dòng header trong Excel file
        Tìm dòng có nhiều giá trị text nhất và chứa các từ khóa liên quan
        """
        keywords = [
            'mã căn', 'ma can', 'apartment', 'căn hộ', 'can ho',
            'tên', 'name', 'họ tên', 'ho ten', 'liên hệ', 'lien he',
            'sdt', 'phone', 'số điện thoại', 'so dien thoai', 'điện thoại', 'dien thoai'
        ]
        
        best_row = 0
        best_score = 0
        
        # Kiểm tra tối đa 10 dòng đầu tiên
        for i in range(min(max_rows_to_check, len(df))):
            score = 0
            row = df.iloc[i]
            
            for value in row:
                if pd.notna(value):
                    value_str = str(value).lower().strip()
                    # Tính điểm dựa trên số lượng keyword khớp
                    for keyword in keywords:
                        if keyword in value_str:
                            score += 2
                    # Thêm điểm cho các giá trị text
                    if any(char.isalpha() for char in value_str):
                        score += 1
            
            if score > best_score:
                best_score = score
                best_row = i
        
        return best_row

    @staticmethod
    def parse_contact_file(file) -> dict:
        """Parse file Excel/CSV và trả về dữ liệu contact JSON"""
        try:
            if file.name.lower().endswith('.csv'):
                data = ContactDataService._parse_contact_csv(file)
            elif file.name.lower().endswith(('.xlsx', '.xls')):
                data = ContactDataService._parse_contact_excel(file)
            else:
                return {"success": False, "error": "Định dạng file không được hỗ trợ (CSV, XLS, XLSX)"}
            
            return data
            
        except Exception as e:
            logger.error(f"Error parsing contact file: {str(e)}")
            return {"success": False, "error": f"Lỗi khi đọc file: {str(e)}"}
    
    @staticmethod
    def _parse_contact_csv(file) -> dict:
        """Parse CSV file cho contact data"""
        contacts = []
        errors = []
        duplicate_count = 0
        multi_phone_count = 0
        
        try:
            # Đọc nội dung file
            content = file.read().decode('utf-8-sig')
            csv_reader = csv.DictReader(StringIO(content))
            
            # Tìm mapping cột
            column_map = ContactDataService.find_column_mapping(list(csv_reader.fieldnames))
            
            # Kiểm tra xem có đủ cột bắt buộc không
            missing_columns = []
            for required_col in ContactDataService.REQUIRED_COLUMNS:
                if required_col not in column_map:
                    missing_columns.append(required_col)
            
            if missing_columns:
                return {"success": False, "error": f"Thiếu các cột bắt buộc: {', '.join(missing_columns)}"}
            
            row_number = 1
            for row in csv_reader:
                row_number += 1
                try:
                    # Xử lý nhiều số điện thoại trong một dòng
                    contact_list = ContactDataService._process_contact_row_multi_phone(row, column_map, row_number)
                    
                    if len(contact_list) > 1:
                        multi_phone_count += 1
                        print(f"Row {row_number}: Found {len(contact_list)} phone numbers")
                    
                    for contact in contact_list:
                        if contact:
                            # Kiểm tra trùng lặp
                            if ContactDataService._is_duplicate_contact(contact, contacts):
                                duplicate_count += 1
                                print(f"Duplicate found at row {row_number}: {contact['apartment_code']} - {contact['name']} - {contact['phone_number']}")
                            else:
                                contacts.append(contact)
                                
                except Exception as row_error:
                    errors.append(f"Dòng {row_number}: {str(row_error)}")
                    continue
            
        except Exception as e:
            return {"success": False, "error": f"Lỗi đọc file CSV: {str(e)}"}
        
        return {
            'success': True,
            'total_rows': len(contacts),
            'duplicates_skipped': duplicate_count,
            'multi_phone_rows': multi_phone_count,
            'data': contacts,
            'errors': errors
        }
    
    @staticmethod
    def _is_duplicate_contact(contact, existing_contacts):
        """
        Kiểm tra xem contact có bị trùng lặp không
        Trùng lặp khi: apartment_code, name, và phone_number đều giống nhau
        """
        contact_key = (
            contact.get('apartment_code', '').strip().upper(),
            contact.get('name', '').strip().lower(),
            contact.get('phone_number', '').strip()
        )
        
        for existing_contact in existing_contacts:
            existing_key = (
                existing_contact.get('apartment_code', '').strip().upper(),
                existing_contact.get('name', '').strip().lower(),
                existing_contact.get('phone_number', '').strip()
            )
            
            if contact_key == existing_key and all(contact_key):  # Đảm bảo không có giá trị rỗng
                return True
        
        return False

    @staticmethod
    def _parse_contact_excel(file) -> dict:
        """Parse Excel file cho contact data - hỗ trợ nhiều sheet và xử lý merged cells"""
        all_contacts = []
        all_errors = []
        sheet_info = []
        duplicate_count = 0
        multi_phone_count = 0
        
        try:
            # Đọc tất cả các sheet
            excel_file = pd.ExcelFile(BytesIO(file.read()))
            
            for sheet_name in excel_file.sheet_names:
                try:
                    # Đọc sheet mà không chỉ định header trước
                    df_raw = pd.read_excel(excel_file, sheet_name=sheet_name, header=None)
                    
                    # Bỏ qua sheet trống
                    if df_raw.empty:
                        continue
                    
                    # Xử lý merged cells
                    df_merged = ContactDataService._handle_merged_cells(df_raw)
                    
                    # Tự động phát hiện dòng header
                    header_row = ContactDataService._detect_header_row(df_merged)
                    
                    # Đọc lại với header đã xác định
                    df = pd.read_excel(excel_file, sheet_name=sheet_name, header=header_row)
                    
                    # Xử lý merged cells cho DataFrame với header
                    df = ContactDataService._handle_merged_cells(df)
                    
                    # Làm sạch DataFrame
                    df = ContactDataService._clean_merged_dataframe(df)
                    
                    # Bỏ qua nếu không có dữ liệu sau khi làm sạch
                    if df.empty:
                        continue
                    
                    # Tìm mapping cột
                    print(f"Processing sheet: {sheet_name}")
                    print(f"Columns found: {list(df.columns)}")
                    column_map = ContactDataService.find_column_mapping(list(df.columns))
                    
                    # Kiểm tra xem có đủ cột bắt buộc không
                    missing_columns = []
                    for required_col in ContactDataService.REQUIRED_COLUMNS:
                        if required_col not in column_map:
                            missing_columns.append(required_col)
                    
                    if missing_columns:
                        all_errors.append(f"Sheet '{sheet_name}': Thiếu các cột bắt buộc: {', '.join(missing_columns)}")
                        continue
                    
                    sheet_contacts = []
                    sheet_errors = []
                    sheet_duplicates = 0
                    sheet_multi_phone = 0
                    
                    for index, row in df.iterrows():
                        # Bỏ qua các dòng trống hoàn toàn
                        if row.isna().all():
                            continue
                            
                        row_number = index + header_row + 2  # +2 vì index bắt đầu từ 0 và có header
                        try:
                            # Chuyển đổi pandas Series thành dict
                            row_dict = row.to_dict()
                            
                            # Kiểm tra xem dòng có dữ liệu thực sự không (không phải chỉ merged cells)
                            has_real_data = False
                            for standard_col, file_col in column_map.items():
                                value = row_dict.get(file_col, "")
                                if pd.notna(value) and str(value).strip():
                                    has_real_data = True
                                    break
                            
                            if not has_real_data:
                                continue
                            
                            # Xử lý nhiều số điện thoại trong một dòng
                            contact_list = ContactDataService._process_contact_row_multi_phone(row_dict, column_map, row_number, sheet_name)
                            
                            if len(contact_list) > 1:
                                sheet_multi_phone += 1
                                multi_phone_count += 1
                                print(f"Row {row_number}: Found {len(contact_list)} phone numbers")
                            
                            for contact in contact_list:
                                if contact:
                                    # Kiểm tra trùng lặp
                                    if ContactDataService._is_duplicate_contact(contact, all_contacts):
                                        sheet_duplicates += 1
                                        duplicate_count += 1
                                        print(f"Duplicate found at row {row_number}: {contact['apartment_code']} - {contact['name']} - {contact['phone_number']}")
                                    else:
                                        sheet_contacts.append(contact)
                                        all_contacts.append(contact)
                                        
                        except Exception as row_error:
                            error_msg = f"Sheet '{sheet_name}' - Dòng {row_number}: {str(row_error)}"
                            sheet_errors.append(error_msg)
                            all_errors.append(error_msg)
                            continue
                    
                    sheet_info.append({
                        'sheet_name': sheet_name,
                        'contacts_count': len(sheet_contacts),
                        'errors_count': len(sheet_errors),
                        'duplicates_count': sheet_duplicates,
                        'multi_phone_count': sheet_multi_phone,
                        'header_row': header_row
                    })
                    
                except Exception as sheet_error:
                    error_msg = f"Lỗi xử lý sheet '{sheet_name}': {str(sheet_error)}"
                    all_errors.append(error_msg)
                    continue
            
        except Exception as e:
            return {"success": False, "error": f"Lỗi đọc file Excel: {str(e)}"}
        
        return {
            'success': True,
            'total_rows': len(all_contacts),
            'duplicates_skipped': duplicate_count,
            'multi_phone_rows': multi_phone_count,
            'data': all_contacts,
            'errors': all_errors,
            'sheet_info': sheet_info
        }
    
    @staticmethod
    def _process_contact_row_multi_phone(row: dict, column_map: dict, row_number: int, sheet_name: str = "") -> list:
        """
        Xử lý một dòng dữ liệu contact có thể chứa nhiều số điện thoại
        Trả về danh sách các contact riêng biệt cho mỗi số điện thoại
        
        Args:
            row (dict): Dữ liệu dòng
            column_map (dict): Mapping cột
            row_number (int): Số dòng (để debug)
            sheet_name (str): Tên sheet (nếu có)
            
        Returns:
            list: Danh sách các contact dict
        """
        contacts = []
        
        # Lấy dữ liệu từ các cột
        apartment_code = ""
        contact_name = ""
        phone_string = ""
        
        for standard_col, file_col in column_map.items():
            value = row.get(file_col, "")
            
            # Xử lý giá trị None/NaN
            if pd.isna(value) or value is None:
                value = ""
            else:
                value = str(value).strip()
            
            if standard_col == 'apartment_code':
                apartment_code = value
            elif standard_col == 'contact_name':
                contact_name = value
            elif standard_col == 'phone_number':
                phone_string = value
        
        # Kiểm tra dữ liệu bắt buộc
        if not apartment_code:
            raise ValueError("Mã căn không được để trống")
        if not contact_name:
            raise ValueError("Tên liên hệ không được để trống")
        if not phone_string:
            raise ValueError("Số điện thoại không được để trống")
        
        # Tách và xử lý nhiều số điện thoại
        phone_numbers = ContactDataService.extract_multiple_phones(phone_string)
        
        if not phone_numbers:
            raise ValueError(f"Không tìm thấy số điện thoại hợp lệ trong: {phone_string}")
        
        # Phân tích mã căn (chỉ cần làm một lần)
        building, floor, house_number = ContactDataService.parse_apartment_code(apartment_code)
        
        if not building:
            raise ValueError(f"Không thể phân tích mã căn: {apartment_code}")
        
        # Tạo contact cho mỗi số điện thoại
        for i, phone_number in enumerate(phone_numbers):
            contact = {
                'apartment_code': apartment_code,
                'name': contact_name,
                'phone_number': phone_number,
                'building': building,
                'floor': floor or "",
                'house_address': house_number or "",
                'sheet_name': sheet_name,
                'phone_index': i + 1,  # Thứ tự số điện thoại trong cùng một dòng
                'total_phones': len(phone_numbers),  # Tổng số điện thoại trong dòng
                'original_phone_string': phone_string  # Lưu chuỗi gốc để debug
            }
            
            contacts.append(contact)
        
        return contacts

    @staticmethod
    def _process_contact_row(row: dict, column_map: dict, row_number: int, sheet_name: str = "") -> dict:
        """
        Xử lý một dòng dữ liệu contact với format mới (backward compatibility)
        Chỉ lấy số điện thoại đầu tiên nếu có nhiều số
        """
        contact_list = ContactDataService._process_contact_row_multi_phone(row, column_map, row_number, sheet_name)
        return contact_list[0] if contact_list else None

    @staticmethod
    def _remove_duplicates(contacts: list) -> list:
        """Loại bỏ các contact trùng lặp dựa trên số điện thoại"""
        seen_phones = set()
        unique_contacts = []
        
        for contact in contacts:
            phone = contact.get('phone_number', '')
            if phone and phone not in seen_phones:
                seen_phones.add(phone)
                unique_contacts.append(contact)
        
        return unique_contacts
    
    @staticmethod
    def export_contacts_to_json(contacts: list, file_path: str = None) -> str:
        """Export danh sách contacts ra file JSON"""
        import json
        
        json_data = {
            'exported_at': timezone.now().isoformat(),
            'total_contacts': len(contacts),
            'contacts': contacts
        }
        
        json_string = json.dumps(json_data, ensure_ascii=False, indent=2)
        
        if file_path:
            with open(file_path, 'w', encoding='utf-8') as f:
                f.write(json_string)
        
        return json_string
    
    @staticmethod
    def get_contact_statistics(contacts: list) -> dict:
        """Lấy thống kê về danh sách contacts"""
        if not contacts:
            return {
                'total_contacts': 0,
                'buildings': [],
                'floors': [],
                'valid_phones': 0,
                'multi_phone_contacts': 0
            }
        
        buildings = set()
        floors = set()
        valid_phones = 0
        multi_phone_contacts = 0
        
        for contact in contacts:
            if contact.get('building'):
                buildings.add(contact['building'])
            if contact.get('floor'):
                floors.add(contact['floor'])
            if ContactDataService.is_valid_contact_phone(contact.get('phone_number', '')):
                valid_phones += 1
            if contact.get('total_phones', 1) > 1:
                multi_phone_contacts += 1
        
        return {
            'total_contacts': len(contacts),
            'buildings': sorted(list(buildings)),
            'floors': sorted(list(floors)),
            'valid_phones': valid_phones,
            'buildings_count': len(buildings),
            'floors_count': len(floors),
            'multi_phone_contacts': multi_phone_contacts
        }


# Sử dụng trong views.py:
"""
from .services import ContactDataService

def upload_contact_file(request):
    if request.method == 'POST' and 'file' in request.FILES:
        file = request.FILES['file']
        
        try:
            result = ContactDataService.parse_contact_file(file)
            
            # Lấy thống kê
            stats = ContactDataService.get_contact_statistics(result['data'])
            
            # Export ra JSON nếu cần
            json_string = ContactDataService.export_contacts_to_json(result['data'])
            
            return JsonResponse({
                'success': True,
                'message': f'Đã xử lý {result["total_rows"]} contacts (loại bỏ {result["duplicates_skipped"]} trùng lặp, {result["multi_phone_rows"]} dòng có nhiều SĐT)',
                'result': result,
                'statistics': stats
            })
            
        except JsonResponse as e:
            return JsonResponse({
                'success': False,
                'error': str(e)
            }, status=400)
    
    return JsonResponse({'success': False, 'error': 'No file provided'}, status=400)
"""