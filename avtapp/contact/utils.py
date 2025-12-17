import re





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
    apartment_code = apartment_code.upper()

    pattern_BBFFUU = r'(?P<building>.+)(?P<floor>\d\d[A-Z]?)(?P<unit>\d\d[A-Z]?)'
    match = re.search(pattern_BBFFUU, apartment_code)
    if match:
        return match.group('building'), match.group('floor'), match.group('unit')

    pattern_PPUU = r'(?P<project>.+[A-Z])(?P<unit>\d+[A-Z]?)'
    match = re.search(pattern_PPUU, apartment_code)
    if match:
        return match.group('project'), '1', match.group('unit')

    pattern_BFFUU = r'(?P<building>.+)(?P<floor>..)(?P<unit>..)'
    match = re.search(pattern_BFFUU, apartment_code)
    if match:
        return match.group('building'), match.group('floor'), match.group('unit')
    pattern_BFU = r'(?P<building>.+)(?P<floor>.)(?P<unit>.)'
    match = re.search(pattern_BFU, apartment_code)
    if match:
        return match.group('building'), match.group('floor'), match.group('unit')

    apartment_code = apartment_code.strip().upper()
    # Tìm chữ cái đầu tiên từ trái sang phải (tòa nhà)
    l = len(apartment_code) - 1
    unit_end = l + 1
    while l >= 0 and apartment_code[l].isalpha():
        l -= 1
    for _ in range(2):
        l -= 1 if l >= 0 and apartment_code[l].isdigit() else 0
    if l < 0:
        return None, None, None
    unit = apartment_code[l + 1:unit_end]
    floor_end = l + 1
    while l >= 0 and apartment_code[l].isalpha():
        l -= 1
    for _ in range(2):
        l -= 1 if l >= 0 and apartment_code[l].isdigit() else 0
    if l < 0:
        return None, None, None
    floor = apartment_code[l + 1:floor_end]
    building = apartment_code[:l + 1]
    return building, floor, unit
