"""WebSocket client that receives server pushes on a background thread"""

import json
import queue
import threading

from websockets.exceptions import WebSocketException
from websockets.sync.client import connect as ws_connect

DISCONNECTED = {"type": "disconnected"}

def build_ws_url(server_url: str, match_id: str) -> str:
    """Turn the REST base URL into the match WS URL"""
    base = server_url.rstrip("/")
    if base.startswith("https://"):
        # set the base url to start with wss instead, plus whatever comes after slicing off the http part
        base = "wss://" + base[len('https://'):]
    elif base.startswith("http://"):
        base = "ws://" + base[len("http://"):]
    return f"{base}/ws/matches/{match_id.strip()}"

class WsClient:
    def __init__(self, url: str, player_id: str, connect=ws_connect):
        self._url = url
        self._player_id = player_id
        self._connect = connect # NOTE: injectable so tests can pass a fake
        self._messages: queue.Queue[dict] = queue.Queue()
        self._socket = None
        self._thread = None
        self._closing = threading.Event()


    def start(self) -> None:
        """Connect and start receiving messages."""
        if self._thread is not None:
            return
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()

    def poll(self) -> list[dict]:
        """Return every message received since the last call."""
        messages = []
        while True:
            try:
                messages.append(self._messages.get_nowait())
            except queue.Empty:
                return messages

    def close(self) -> None:
        """Close this connection."""
        self._closing.set() # set the closing flag to true
        socket = self._socket
        if socket is not None:
            try:
                socket.close()
            except Exception:
                pass


    def _run(self) -> None:
        try:
            self._socket = self._connect(
                self._url,
                additional_headers={"Authorization": f"Bearer {self._player_id}"},
            )
            if self._closing.is_set(): # if close() ran while this was connecting
                self._socket.close()
                return
            for raw in self._socket: # blocks until a message arrives, ends when conn closes, each msg goes to _handle
                self._handle(raw)
        except (OSError, TimeoutError, WebSocketException): # catch connection failures so thread doesn't crash with a traceback
            pass
        finally:
            # report drops that were not caused by player
            if not self._closing.is_set():
                self._messages.put(dict(DISCONNECTED))

    def _handle(self, raw) -> None:
        try:
            message = json.loads(raw)
        except (TypeError, ValueError):
            return
        if isinstance(message, dict) and "type" in message:
            self._messages.put(message)