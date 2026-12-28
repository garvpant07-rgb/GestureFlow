"""Windows global hotkeys, polled on the camera thread without keyboard hooks."""
import ctypes
from ctypes import wintypes

class Hotkeys:
    def __init__(self):
        self.user = ctypes.windll.user32
        self.ids = []
        try:
            for ident,key in ((1,0x47),(2,0x51)):
                if not self.user.RegisterHotKey(None,ident,0x4003,key):
                    raise RuntimeError('Global hotkey unavailable; close conflicting apps.')
                self.ids.append(ident)
        except Exception:
            self.close(); raise
    def poll(self):
        msg = wintypes.MSG(); events=[]
        while self.user.PeekMessageW(ctypes.byref(msg),None,0x312,0x312,1):
            events.append(msg.wParam)
        return events
    def close(self):
        for ident in self.ids: self.user.UnregisterHotKey(None,ident)
        self.ids.clear()
