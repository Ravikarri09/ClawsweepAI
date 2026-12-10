"""OS-released file lock; never trusts a stale PID as a singleton."""
import os


class SingleInstance:
    def __init__(self, data_dir):
        data_dir.mkdir(parents=True, exist_ok=True)
        self.path = data_dir / 'instance.lock'
        self.stream = None

    def acquire(self):
        self.stream = self.path.open('a+b')
        try:
            self.stream.seek(0)
            # Windows denies reads of the byte once another process locks it.
            if self.path.stat().st_size == 0:
                self.stream.write(b'0')
                self.stream.flush()
            self.stream.seek(0)
            if os.name == 'nt':
                import msvcrt
                msvcrt.locking(self.stream.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(self.stream, fcntl.LOCK_EX | fcntl.LOCK_NB)
            return True
        except OSError:
            self.stream.close()
            self.stream = None
            return False

    def release(self):
        if self.stream:
            self.stream.close()
            self.stream = None
