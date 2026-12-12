__all__ = [
    "run_in_report_thread",
]

from concurrent.futures import ThreadPoolExecutor

from django.db import connections

REPORT_THREADS = 4

_executor = ThreadPoolExecutor(max_workers=REPORT_THREADS, thread_name_prefix="report")


def run_in_report_thread(function, *args, **kwargs):

    def task():
        try:
            return function(*args, **kwargs)
        finally:
            connections.close_all()

    return _executor.submit(task).result()
