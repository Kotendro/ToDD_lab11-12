__all__ = [
    "run_in_report_thread",
]

from concurrent.futures import ThreadPoolExecutor

from django.db import connections

REPORT_THREADS = 4

_executor = ThreadPoolExecutor(max_workers=REPORT_THREADS, thread_name_prefix="report")


def run_in_report_thread(function, *args, **kwargs):
    """
    Выполнить запрос данных и формирование отчёта в отдельном потоке
    из пула и дождаться результата.

    У каждого потока своё соединение с БД, поэтому после работы
    соединения потока закрываются - иначе потоки пула держали бы
    их открытыми. Исключение из потока пробрасывается в вызывающий код.
    """

    def task():
        try:
            return function(*args, **kwargs)
        finally:
            connections.close_all()

    return _executor.submit(task).result()
