import cv2
import numpy as np
import queue

class queueManager:
    def __init__(self, max_size: int = 0):
        self._queue: queue.Queue = queue.Queue(maxsize=max_size)

    def enqueue(self, item):
        try:
            print("Enqueuing item...")
            self._queue.put_nowait(item)
            return True
        except queue.Full:
            return False

    def dequeue(self):
        try:
            # print("Dequeuing item...")
            return self._queue.get_nowait()
        except queue.Empty:
            return None

    def is_empty(self) -> bool:
        return self._queue.empty()

    def is_full(self) -> bool:
        return self._queue.full()
