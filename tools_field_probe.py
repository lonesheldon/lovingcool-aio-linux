import os, sys, time, glob, datetime
F = [(4,"cpu temp"),(7,"cpu util"),(8,"cpu power"),(10,"cpu freq (x100MHz)"),(12,"cpu vid"),(14,"gpu temp"),(17,"gpu util"),(18,"gpu power"),(20,"gpu freq (x100MHz)"),(22,"cpu fan hi"),(24,"sys fan hi"),(34,"mem util"),(43,"mem temp"),(46,"mem freq (x100MHz)")]
mode = int(sys.argv[1]) if len(sys.argv) > 1 else 0
node = next(("/dev/" + os.path.basename(d) for d in sorted(glob.glob("/sys/class/hidraw/hidraw*")) if "HID_ID=0003:00005131:0000200B" in open(d + "/device/uevent").read().upper()), None)
if not node: sys.exit("display not found")
def base():
    p = [0] * 64; p[0], p[1], p[2], p[3] = 1, 0, 1, 2
    p[4] = 41; p[7] = 12; p[8] = 65; p[10] = 42; p[34] = 34; p[35] = 0
    n = datetime.datetime.now()
    p[26], p[27], p[28], p[29], p[30], p[31], p[32], p[33] = n.year // 100, n.year % 100, n.month, n.day, n.hour, n.minute, n.second, n.isoweekday() % 7
    p[37] = p[41] = p[42] = p[48] = mode; p[38] = 5; p[39] = 0; p[40] = 1
    return p
fd = os.open(node, os.O_WRONLY)
def hold(p, secs):
    end = time.time() + secs
    while time.time() < end:
        q = list(p); n = datetime.datetime.now(); q[30], q[31], q[32] = n.hour, n.minute, n.second
        os.write(fd, b"\x00" + bytes(q[1:]) + b"\x00"); time.sleep(0.2)
print("BASE: 41C 12%% 65W 4.2GHz mem34 (mode %d) - note what you see" % mode, flush=True); hold(base(), 6)
for idx, name in F:
    p = base(); p[idx] = 77
    print("byte %2d = 77  ->  %s" % (idx, name), flush=True); hold(p, 4)
os.close(fd); print("done")
