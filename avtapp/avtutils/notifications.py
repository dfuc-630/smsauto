import requests
import os
import csv

NOTIHUB = os.environ.get('NOTIHUB', '')
noti_url = f"https://{NOTIHUB}/api/v2/post_notification"

current_dir_path = os.path.dirname(__file__)
# Đường dẫn đến thư mục cha của avtutils (home)
parent_dir_path = os.path.abspath(os.path.join(current_dir_path, os.pardir))
# Đường dẫn đến tệp notification_template.csv # avthrm\notification_template.csv
notification_template_file_path = os.path.join(parent_dir_path, 'notification_template.csv')


def get_notification_templates(file_path):
    with open(file_path, 'r', newline='') as csvfile:
        reader = csv.DictReader(csvfile)
        notification_templates = {row['title']: row['content'] for row in reader}
    return notification_templates


notification_templates = get_notification_templates(notification_template_file_path)


def send_notification(link, recipients, template, image_link, context=None):
    if not recipients:
        return None
    context = context or {}
    content = notification_templates.get(template)
    if not content:
        return None
    content = content.format(**context)
    data = {
        "user_id_list": recipients, "link": link,
        "image_link": image_link, "content": content,
        "template": template,  # optional
    }
    response = requests.post(noti_url, json=data)

    # Xử lý phản hồi từ API (nếu cần)
    return response.ok


def deprecated_send_notification(link, recipients, someone, action_type, template, object, image_link, context=None):
    if not recipients:
        return None
    context = context or {}
    context.update(dict(someone=someone, action=action_type, object=object))
    content = notification_templates.get(template)
    if not content:
        return None
    content = content.format(**context)
    data = {
        "user_id_list": recipients, "link": link,
        "image_link": image_link, "content": content,
        "template": template,  # optional
    }
    response = requests.post(noti_url, json=data)

    # Xử lý phản hồi từ API (nếu cần)
    return response.ok
