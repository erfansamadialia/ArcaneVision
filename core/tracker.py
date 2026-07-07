import math

def is_fist(pos, h_img, w_img):
    tips   = [8, 12, 16, 20]
    bases  = [5,  9, 13, 17]
    closed = sum(1 for t, b in zip(tips, bases)
                 if t in pos and b in pos and pos[t][1] > pos[b][1])
    thumb_closed = (4 in pos and 2 in pos and
                    abs(pos[4][0] - pos[2][0]) < w_img * 0.06)
    return closed >= 3 and thumb_closed

def is_open_hand(pos, h_img, w_img):
    tips  = [8, 12, 16, 20]
    bases = [5,  9, 13, 17]
    opened = sum(1 for t, b in zip(tips, bases)
                 if t in pos and b in pos and pos[t][1] < pos[b][1])
    return opened >= 4

def palms_facing(pos0, pos1, w_img):
    if 0 not in pos0 or 9 not in pos0 or 0 not in pos1 or 9 not in pos1:
        return False
    dist        = math.hypot(pos0[9][0]-pos1[9][0], pos0[9][1]-pos1[9][1])
    close_enough = dist < w_img * 0.65
    pairs = list(zip([8, 12, 16, 20], [5, 9, 13, 17]))
    open0 = all(pos0.get(t,(0,0))[1] < pos0.get(b,(0,999))[1]
                for t, b in pairs if t in pos0 and b in pos0)
    open1 = all(pos1.get(t,(0,0))[1] < pos1.get(b,(0,999))[1]
                for t, b in pairs if t in pos1 and b in pos1)
    return close_enough and open0 and open1

def get_palm_center(pos):
    palm_ids = [0, 1, 5, 9, 13, 17]
    pts = [pos[i] for i in palm_ids if i in pos]
    if not pts:
        return None
    return (sum(p[0] for p in pts)//len(pts),
            sum(p[1] for p in pts)//len(pts))

def get_palm_radius(pos, h_img):
    if 0 in pos and 9 in pos:
        d = math.hypot(pos[9][0]-pos[0][0], pos[9][1]-pos[0][1])
        return int(d * 1.1)
    return int(h_img * 0.1)

def is_index_pointing(pos):
    if 8 not in pos or 6 not in pos or 12 not in pos or 10 not in pos:
        return False
    index_extended = pos[8][1] < pos[6][1]
    middle_folded  = pos[12][1] > pos[10][1]
    return index_extended and middle_folded