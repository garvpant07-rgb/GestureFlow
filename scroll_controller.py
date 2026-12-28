"""Pose-controlled wheel scrolling; no accumulated or queued events."""
from math import dist, isfinite, ceil

SCROLL_SPEED = 12.0  # wheel notches per second at 100%
CONFIRM_SECONDS = .18


def classify(hand, aspect=1.0):
    if hand is None or len(hand) != 21:
        return 0
    p = [(v.x * aspect, v.y, getattr(v, 'z', 0)*aspect) for v in hand]
    if not all(isfinite(x) for point in p for x in point): return 0
    palm = dist(p[0], p[9])
    if palm < .015: return 0
    def straight(ids):
        a,b,c,d = [p[i] for i in ids]
        length = dist(a,b)+dist(b,c)+dist(c,d)
        return dist(a,d)/max(length,1e-9)
    fingers=[]
    for i in (5,9,13,17):
        ratio=straight(range(i,i+4))
        reach=dist(p[0],p[i+3])-dist(p[0],p[i+1])
        fingers.append(1 if ratio>.88 and reach>.18*palm else 0 if ratio<.78 or reach<.04*palm else -1)
    ratio=straight((1,2,3,4))
    separation=dist(p[4],p[5])/palm
    thumb=1 if ratio>.87 and separation>.65 else 0 if separation<.45 or ratio<.73 else -1
    if fingers==[1,0,0,0] and thumb==0: return 1
    if fingers==[0,0,0,0] and thumb==1: return -1
    return 0

class ScrollController:
    def __init__(self, speed=100):
        self.set_speed(speed)
        self.reset()
    def set_speed(self, speed):
        if not 1 <= speed <= 1000: raise ValueError("Speed must be 1–1000 percent")
        self.rate = SCROLL_SPEED * speed / 100
        self.last_emit = None
    def reset(self):
        self.pose=0; self.since=0.; self.last_emit=None; self.last_frame=None; self.status='IDLE'
    def update(self, hand, now, aspect=1., enabled=True):
        if not enabled or hand is None:
            self.reset(); self.status='PAUSED' if not enabled else 'NO HAND'; return 0
        if self.last_frame is not None and now-self.last_frame>.25: self.reset()
        self.last_frame=now
        pose=classify(hand,aspect)
        if not pose:
            self.reset(); return 0
        if pose!=self.pose:
            self.pose=pose; self.since=now; self.last_emit=None; self.status='CONFIRMING'; return 0
        if now-self.since<CONFIRM_SECONDS: return 0
        self.status='SCROLL UP' if pose>0 else 'SCROLL DOWN'
        if self.last_emit is None:
            self.last_emit=now; return pose
        interval=1/self.rate
        elapsed=now-self.last_emit
        steps=int((elapsed+1e-9)/interval)
        if steps:
            # Keep fractional timing only; never replay a backlog after a stall.
            self.last_emit += steps*interval
            return pose*min(steps, max(2, ceil(self.rate / 15)))
        return 0
