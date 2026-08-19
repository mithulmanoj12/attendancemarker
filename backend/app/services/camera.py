"""Camera abstraction for USB and IP cameras."""

import cv2
import time
import logging

logger = logging.getLogger(__name__)

class CameraSource:
    def __init__(self, source="0"):
        self.source = source
        self.cap = None

    def start(self):
        try:
            # Handle integer for USB webcam vs string for IP stream
            source_val = int(self.source) if str(self.source).isdigit() else self.source
            self.cap = cv2.VideoCapture(source_val)
            if not self.cap.isOpened():
                logger.error(f"Failed to open camera source: {self.source}")
                return False
            return True
        except Exception as e:
            logger.error(f"Error starting camera {self.source}: {e}")
            return False

    def stop(self):
        if self.cap:
            self.cap.release()
            self.cap = None

    def get_frame(self, resize_to: tuple = (640, 480)):
        """Generator that yields frames, optionally resized for performance.
        
        Args:
            resize_to: Tuple (width, height) to resize frames. Default 640x480.
                      Set to None to skip resizing.
        """
        if not self.cap:
            if not self.start():
                return
        
        while self.cap and self.cap.isOpened():
            ret, frame = self.cap.read()
            if not ret:
                time.sleep(0.1) # Wait briefly before retrying
                continue
            
            # Resize frame for faster processing
            if resize_to:
                frame = cv2.resize(frame, resize_to, interpolation=cv2.INTER_LINEAR)
            
            yield frame

    def get_jpeg_frame(self):
        """Generator that yields jpeg-encoded frames for MJPEG streaming."""
        for frame in self.get_frame():
            ret, buffer = cv2.imencode('.jpg', frame, [int(cv2.IMWRITE_JPEG_QUALITY), 70])
            if ret:
                yield buffer.tobytes()
