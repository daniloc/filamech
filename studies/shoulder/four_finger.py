"""Four-finger trials with R3 pull tabs, R4 breakaways or R5 braced roots."""

from armature import joint, limb_cup, skeleton
from armature.limb_cup import BED, HALF_GAP, MID
from armature.scale import S
from armature.solids import box, prism, rod, union

END = -4.6


def socket(body=None, *, braced=False):
    """Split a +Y limb cup in printed mm before dropping the part onto the bed."""
    # Stop ahead of the main keyhole. Keep the original mouth and detents
    # on each finger. The cut ends in a semicircle across each side wall.
    if body is None:
        body = skeleton.up(joint.coupons()[1]).scale(S)
    if braced:
        return limb_cup.socket(body)
    kerf = box(-8, 8, END, 4, MID-HALF_GAP, MID+HALF_GAP)
    return body - (kerf + rod(HALF_GAP, (-8, END, MID), "x", 16, 48))


def pull_tab():
    # Two layers of web in a four-layer split. One layer of clearance
    # above and below except at small teeth near the outside of the jaw.
    # The outer grip stands on the bed and draws the web out sideways.
    outline = [(1.35,-4.0),(6.45,-4.0),(6.45,2.25),(3.25,2.25),
               (3.48,1.0),(3.64,0),(3.48,-1),(3.06,-2),(2.14,-3)]
    strip = prism(outline, MID-.2, MID+.2)
    grip = box(5.95,8.1,-4.0,2.25,BED,MID+.2)
    teeth = [box(x-.45,x+.45,y-.26,y+.26,MID-.5,MID+.5)
             for x,y in [(3.51,-3.35),(4.66,-.65),(4.23,1.67)]]
    return union([strip, grip, *teeth])


def coupon():
    web = pull_tab()
    return socket() + web + web.mirror((1,0,0))


def breakaway(body=None, *, braced=False):
    return limb_cup.supported(socket(body, braced=braced))
