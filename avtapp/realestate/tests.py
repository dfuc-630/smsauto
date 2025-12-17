# # from django.test import TestCase
# #
# # # Create your tests here.
#
#
# from openpyxl import load_workbook
#
# wb = load_workbook("SmsAuto2025-Sample01.xlsx", read_only=True)
# ws = wb.active
#
# for row in ws.iter_rows(values_only=True):
#     print(row)

from openpyxl import load_workbook


def read_excel_as_dicts(filepath, sheet_name=None):
    # Open workbook in read-only mode (low memory)
    # wb = load_workbook(filepath, read_only=True, data_only=True)
    wb = load_workbook(filepath, data_only=True)
    ws = wb[sheet_name] if sheet_name else wb.active

    # Build a lookup table of merged cell ranges
    merged_lookup = {}
    for merged_range in ws.merged_cells.ranges:
        top_left = merged_range.min_row, merged_range.min_col
        print(top_left)
        value = ws.cell(*top_left).value
        for row in range(merged_range.min_row, merged_range.max_row + 1):
            for col in range(merged_range.min_col, merged_range.max_col + 1):
                merged_lookup[(row, col)] = value

    # Get the header row
    headers = [cell for cell in next(ws.iter_rows(values_only=True))]

    # Iterate over the remaining rows
    for row in ws.iter_rows(values_only=False):
        # yield dict(zip(headers, row))
        if not row:
            continue
        print(dict(zip(headers, [merged_lookup.get((cell.row, cell.column), cell.value) for cell in row])))
        # print(dict(zip(headers, row)))

    wb.close()


read_excel_as_dicts("SmsAuto2025-Sample01.xlsx")
# for row_dict in read_excel_as_dicts("SmsAuto2025-Sample01.xlsx"):
#     print(row_dict)
