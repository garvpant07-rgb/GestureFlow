import unittest
from types import SimpleNamespace as P
from scroll_controller import classify, ScrollController

def hand(index=False,thumb=False,all_open=False,mirror=False):
    pts=[(0.,0.)]*21; pts[0]=(0,.4)
    for j,i in enumerate((5,9,13,17)):
        x=(j-1.5)*.055
        pts[i]=(x,.2); pts[i+1]=(x,.13)
        pts[i+2]=(x,.06) if all_open or (j==0 and index) else (x+.025,.17)
        pts[i+3]=(x,-.01) if all_open or (j==0 and index) else (x+.025,.23)
    pts[1]=(-.06,.34); pts[2]=(-.12,.30); pts[3]=(-.18,.26) if thumb else (-.09,.24); pts[4]=(-.24,.22) if thumb else (-.08,.21)
    return [P(x=.5+(-x if mirror else x),y=y+.3,z=0) for x,y in pts]
class Tests(unittest.TestCase):
    def test_poses(self):
        for m in (False,True):
            for i,t,a,w in [(1,0,0,1),(0,1,0,-1),(0,0,0,0),(1,1,0,0),(0,1,1,0)]:
                self.assertEqual(classify(hand(i,t,a,m)),w)
    def test_hold_and_stop(self):
        c=ScrollController(); h=hand(index=True)
        self.assertEqual([c.update(h,t) for t in (0,.1,.19,.23,.37)],[0,0,1,0,2]); self.assertEqual(c.update(None,.38),0); self.assertEqual(c.update(h,.39),0)
    def test_pause_reverse(self):
        c=ScrollController(); h=hand(thumb=True)
        self.assertEqual(c.update(h,0,enabled=False),0); self.assertEqual(c.update(h,.1),0); self.assertEqual(c.update(h,.29),-1); self.assertEqual(c.update(hand(index=True),.3),0)
    def test_gap(self):
        c=ScrollController(); h=hand(index=True); c.update(h,0); self.assertEqual(c.update(h,.5),0)
    def test_speed(self):
        for fps in (15,30):
            for speed in (1,50,85,100,150,200,300,500,800,1000):
                for direction in (1,-1):
                    c=ScrollController(speed); h=hand(index=direction==1,thumb=direction==-1)
                    values=[c.update(h,i/fps) for i in range(10*fps)]
                    self.assertTrue(all(v*direction>=0 for v in values))
                    self.assertAlmostEqual(abs(sum(values)), 9.8*12*speed/100,delta=max(3,12*speed/100/fps+2))
                    self.assertEqual(c.update(None,10),0)
    def test_live_speed(self):
        c=ScrollController(100); h=hand(index=True)
        c.update(h,0); c.update(h,.2)
        c.set_speed(200); self.assertEqual(c.rate,24)
        self.assertEqual(c.update(None,.21),0)
        self.assertEqual(c.update(h,.22),0)
        c.set_speed(20); self.assertAlmostEqual(c.rate,2.4)
    def test_invalid_speed(self):
        for speed in (0,1001):
            with self.assertRaises(ValueError): ScrollController(speed)
if __name__=='__main__': unittest.main()
