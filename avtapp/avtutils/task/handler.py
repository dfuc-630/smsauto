from enum import Enum
from django.core.cache import cache
from django.utils import timezone
import threading
from typing import Union
from uuid import uuid1
import logging
import time

logger = logging.getLogger(__name__)


class TasksHandler:
    def __init__(self):
        self.running_task_list = {}

    def run_task(self, task_progress, *args, **kwargs):
        task_progress.set(Status.STARTED, progress_message="The process has been started")
        while True:
            try:
                print(task_progress.method, *args)
                output = task_progress.method(*args, **kwargs) if task_progress.method else 'Fail'
                if task_progress.loop < 0:
                    break
                # task_progress.loop += 1
                time.sleep(15)
            except Exception as ex:
                logger.exception(ex)
        task_progress.set(Status.SUCCESS, output=output)

    def start_loop_task(self, method_name, method, *args, **kwargs):
        task_progress = TaskProgress(name=method_name, method=method, loop=1)
        t = threading.Thread(target=self.run_task, args=[task_progress, *args], kwargs=kwargs)
        t.setDaemon(True)
        t.start()
        task_id = task_progress.get_task_id()
        self.running_task_list[task_id] = task_progress

    def start_task(self, method_name, method, *args, **kwargs):
        task_progress = TaskProgress(name=method_name, method=method, loop=-1)
        t = threading.Thread(target=self.run_task, args=[task_progress, *args], kwargs=kwargs)
        t.setDaemon(True)
        t.start()
        task_id = task_progress.get_task_id()
        self.running_task_list[task_id] = task_progress

    @staticmethod
    def get_task_progress(task_id: str):
        return cache.get(task_id)

    def get_all_tasks(self):
        running_tasks = [TasksHandler.get_task_progress(task_id) for task_id in self.running_task_list]
        for task in running_tasks:
            if not task:
                continue
            if task.status in [Status.STARTED, Status.RUNNING]:
                task.set(Status.RUNNING, progress_message=f"{(timezone.now() - task.start_time).total_seconds()}s")
        return running_tasks


class TaskProgress:
    task_id = str

    # default constructor
    def __init__(self, name, method, loop):
        self.name = name
        self.method = method
        self.loop = loop
        self.start_time = timezone.now()
        self.task_id = str(uuid1())
        self.status = Status.STARTING
        self.progress_message = ''
        self.output = None
        cache.set(self.task_id, self, 3600)

    def set(self,
            status: Enum,
            progress_message: Union[str, None] = None,
            output: Union[str, None] = None, ) -> object:
        self.status = status.value
        self.progress_message = progress_message
        self.output = output

        cache.set(self.task_id, self, 3600)
        return self

    def get_task_id(self):
        return self.task_id


class Status(Enum):
    STARTING = 'STARTING'
    STARTED = 'STARTED'
    RUNNING = 'RUNNING'
    SUCCESS = 'SUCCESS'
