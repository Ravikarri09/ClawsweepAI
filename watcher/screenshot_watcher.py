from pathlib import Path
from watchdog.events import FileSystemEventHandler
from watchdog.observers import Observer
from core.config import EXTENSIONS


class ScreenshotHandler(FileSystemEventHandler):
    def __init__(self, config, processing_queue):
        self.config, self.queue = config, processing_queue

    def submit(self, path):
        path = Path(path).absolute()
        if path.parent == self.config.root and path.suffix.lower() in EXTENSIONS:
            self.queue.submit(path)

    def on_created(self, event):
        if not event.is_directory:
            self.submit(event.src_path)

    def on_modified(self, event):
        if not event.is_directory:
            self.submit(event.src_path)

    def on_moved(self, event):
        if not event.is_directory:
            self.submit(event.dest_path)


class ScreenshotWatcher:
    def __init__(self, config, processing_queue):
        self.config = config
        self.observer = Observer()
        self.handler = ScreenshotHandler(config, processing_queue)

    def start(self):
        self.observer.schedule(self.handler, str(self.config.root), recursive=False)
        self.observer.start()

    def stop(self):
        self.observer.stop()
        self.observer.join()
