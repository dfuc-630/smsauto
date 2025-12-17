
import ast
import json

# Prospect List
def normalize_id_list(value):
    """
    Chuẩn hóa dữ liệu đầu vào thành list[int].
    Hỗ trợ:
    - List python: [1, "2", 3]
    - JSON string: "[1,2,3]"
    - Python list string: "['1','2','3']"
    - Chuỗi thường: "1,2,3"
    """
    if value is None:
        return []

    if isinstance(value, list):
        return [int(i) for i in value if str(i).isdigit()]

    if isinstance(value, str):
        value = value.strip()

        try:
            parsed = json.loads(value)
            if isinstance(parsed, list):
                return [int(i) for i in parsed if str(i).isdigit()]
        except Exception:
            pass

        try:
            parsed = ast.literal_eval(value)
            if isinstance(parsed, list):
                return [int(i) for i in parsed if str(i).isdigit()]
        except Exception:
            pass

        return [int(i) for i in value.split(",") if str(i).strip().isdigit()]

    return [int(i) for i in str(value).split(",") if str(i).strip().isdigit()]