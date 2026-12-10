import logging
from pathlib import Path
from queue import Queue, Empty, Full
from threading import Thread, Lock, Event
from utils.file_utils import wait_for_file_ready


class ProcessingQueue:
    def __init__(self, service):
        self.service = service
        self.queue = Queue(maxsize=10000)
        self.pending = set()
        self.lock = Lock()
        self.stopping = Event()
        self.thread = Thread(target=self._run, name='clawsweep-processor', daemon=False)

    def submit(self, path):
        key = str(Path(path).absolute())
        with self.lock:
            if key in self.pending or self.stopping.is_set():
                return False
            self.pending.add(key)
            try:
                self.queue.put_nowait(key)
            except Full:
                self.pending.discard(key)
                return False  # The periodic root scan will retry.
        return True

    def _run(self):
        while not self.stopping.is_set():
            try:
                path = self.queue.get(timeout=0.5)
            except Empty:
                continue
            try:
                if wait_for_file_ready(path, self.service.config['file_ready_timeout'], self.service.config['stability_seconds'], self.stopping):
                    self.service.process_file(path)
            except Exception:
                logging.getLogger('clawsweep.queue').warning('Image processing deferred; no file deletion performed')
            finally:
                with self.lock:
                    self.pending.discard(path)
                self.queue.task_done()

    def start(self):
        self.thread.start()

    def stop(self):
        self.stopping.set()
        self.thread.join()  # Let active inference and journal completion finish.
