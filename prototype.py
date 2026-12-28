"""GestureFlow V4: continuous finger poses, starts paused."""
import time
import argparse
import cv2
import pyautogui
from camera_manager import CameraManager
from hand_tracking import HandTracker
from scroll_controller import ScrollController
from hotkeys import Hotkeys

TITLE = 'GestureFlow V4 | Ctrl+Alt+G toggle | Ctrl+Alt+Q stop'

def level_to_speed(level):
    return (50, 100, 150, 225, 300, 400, 500, 650, 800, 1000)[max(1, min(10, level))-1]

def main():
    parser=argparse.ArgumentParser(description="GestureFlow continuous scrolling")
    parser.add_argument("--speed", type=int, choices=range(1,1001), metavar="1-1000", default=100, help="Scrolling speed percent (default: 100)")
    args=parser.parse_args()
    level=min(range(1,11), key=lambda n: abs(level_to_speed(n)-args.speed))
    controller=ScrollController(args.speed)
    def change_speed(value):
        nonlocal level
        level=max(1,value)
        if value==0: cv2.setTrackbarPos("Speed 1-10",TITLE,1)
        controller.set_speed(level_to_speed(level))
    camera=tracker=keys=None
    enabled=False; fps=0; last=time.monotonic(); failures=0
    pyautogui.FAILSAFE=True; pyautogui.PAUSE=0
    try:
        keys=Hotkeys(); tracker=HandTracker(); camera=CameraManager()
        cv2.namedWindow(TITLE,cv2.WINDOW_NORMAL)
        cv2.createTrackbar("Speed 1-10",TITLE,level,10,change_speed)
        while True:
            frame=camera.read()
            hand=tracker.detect(frame) if frame is not None else None
            events=keys.poll()
            if 2 in events: break
            if 1 in events: enabled=not enabled; controller.reset()
            now=time.monotonic()
            if frame is None:
                controller.reset(); failures+=1
                if failures>30: raise RuntimeError('Camera stopped sending frames')
                time.sleep(.03); continue
            failures=0
            fps=.9*fps+.1/max(now-last,.001); last=now
            if hand: tracker.draw(frame,hand)
            steps=controller.update(hand,now,frame.shape[1]/frame.shape[0],enabled)
            if steps: pyautogui.scroll(steps)
            for i,line in enumerate((f'FPS: {fps:.0f} | Speed: {level}/10 ({controller.rate:g} ticks/s) | {controller.status}', 'Ctrl+Alt+G: enable/pause | Ctrl+Alt+Q: quit','Index only: UP | Thumb only: DOWN | Other: STOP')):
                cv2.putText(frame,line,(10,25*(i+1)),cv2.FONT_HERSHEY_SIMPLEX,.55,(0,255,255),2)
            cv2.imshow(TITLE,frame)
            key=cv2.waitKey(1)&255
            if key in (ord('q'),27): break
            if key==ord('s'): enabled=not enabled; controller.reset()
            if cv2.getWindowProperty(TITLE,cv2.WND_PROP_VISIBLE)<1: break
    except pyautogui.FailSafeException:
        print('Emergency corner stop')
    finally:
        if keys: keys.close()
        if camera: camera.release()
        if tracker: tracker.close()
        cv2.destroyAllWindows()

if __name__=='__main__': main()
