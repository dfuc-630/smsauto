from datetime import datetime
import time
from .handler import Status, TasksHandler, TaskProgress
from django.core.management import call_command

tasks_handler = TasksHandler()


# def long_running_method(input_data: str, task_progress):
#     task_progress.set(Status.STARTED, progress_message="The process has been started")
#
#     for i in range(20):
#         time.sleep(0.5)
#         task_progress.set(Status.RUNNING, progress_message=f"{5 * i + 1}% has been processed")
#
#     output = f"[{datetime.now()}] input= {input_data}, value from Django"
#     task_progress.set(Status.SUCCESS, output=output)


def start_repeat_worker(method_name, *args, **kwargs):
    task_id = tasks_handler.start_loop_task(method_name, call_command, *[method_name, *args], **kwargs)
    return task_id


def start_worker(method_name, *args, **kwargs):
    task_id = tasks_handler.start_task(method_name, call_command, *[method_name, *args], **kwargs)
    return task_id


def start_repeat_task(method_name, method, *args, **kwargs):
    task_id = tasks_handler.start_loop_task(method_name, method, *args, **kwargs)
    return task_id


def start_long_running_task(method_name, method, *args, **kwargs):
    task_id = tasks_handler.start_task(method_name, method, *args, **kwargs)
    return task_id


def get_all_task_progress():
    return tasks_handler.get_all_tasks()
