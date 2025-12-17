import csv
from io import StringIO


def read_csv_data(csv_file):
    data = []  # List to store CSV data

    # Read the content of the uploaded file and decode it
    csv_data_string = csv_file.read().decode('utf-8')

    # Create a file-like object from the CSV data string
    file_like_object = StringIO(csv_data_string)

    # Use the file-like object as a CSV file
    reader = csv.reader(file_like_object)
    header = next(reader)  # Get the header row

    # Process each row of the CSV data
    for row in reader:
        processed_row = {}
        for i, field in enumerate(header):
            processed_row[field] = row[i]
        data.append(processed_row)

    return data