import os, sys, time, glob, math, datetime
def hid_node():
    for d in sorted(glob.glob("/sys/class/hidraw/hidraw*")):
        try: u = open(d + "/device/uevent").read().upper()
        except OSError: continue
        if "HID_ID=0003:00005131:0000200B" in u: return "/dev/" + os.path.basename(d)
def rd(p, default=None):
    try: return open(p).read().strip()
    except OSError: return default
def find_temp():
    best = None
    for h in sorted(glob.glob("/sys/class/hwmon/hwmon*")):
        n = rd(h + "/name", "")
        if n in ("k10temp", "coretemp", "zenpower"):
            for f in sorted(glob.glob(h + "/temp*_input")):
                lab = rd(f.replace("_input", "_label"), "")
                if lab in ("Tctl", "Package id 0", "Tdie") or best is None: best = f
                if lab in ("Package id 0", "Tctl"): return f
    return best
def find_power():
    for p in glob.glob("/sys/class/powercap/intel-rapl:[0-9]/energy_uj"):
        if rd(p.replace("energy_uj", "name"), "").startswith("package"): return ("rapl", p)
    for h in glob.glob("/sys/class/hwmon/hwmon*"):
        if rd(h + "/name") == "zenpower" and os.path.exists(h + "/power1_input"): return ("hw", h + "/power1_input")
    return None
TEMP, POW = find_temp(), find_power()
def cpu_stat():
    v = list(map(int, open("/proc/stat").readline().split()[1:]))
    return sum(v), v[3] + v[4]
def freq_mhz():
    fs = glob.glob("/sys/devices/system/cpu/cpu[0-9]*/cpufreq/scaling_cur_freq")
    vals = [int(rd(f, "0")) for f in fs]
    if vals: return int(sum(vals) / len(vals) / 1000)
    m = [float(l.split(":")[1]) for l in open("/proc/cpuinfo") if l.startswith("cpu MHz")]
    return int(sum(m) / len(m)) if m else 0
def mem_util():
    d = {l.split(":")[0]: int(l.split()[1]) for l in open("/proc/meminfo")}
    return 100.0 * (d["MemTotal"] - d["MemAvailable"]) / d["MemTotal"]
def build(temp, util, power, mhz, mem, mode, tempF=0):
    p = [0] * 64
    p[0], p[1], p[2], p[3] = 1, 0, 1, 2
    t = math.floor(temp); p[4] = t; p[5] = int((temp - t) * 100); p[6] = tempF
    u = math.floor(util); p[7] = u; p[49] = int((util - u) * 100)
    w = math.floor(power); p[8] = w; p[9] = int((power - w) * 100); p[35] = w // 100
    p[10] = mhz // 100; p[11] = mhz % 100
    m = math.floor(mem); p[34] = m; p[51] = int((mem - m) * 100)
    now = datetime.datetime.now()
    p[26], p[27], p[28], p[29] = now.year // 100, now.year % 100, now.month, now.day
    p[30], p[31], p[32], p[33] = now.hour, now.minute, now.second, now.isoweekday() % 7
    p[37] = mode; p[38] = 5; p[39] = 0; p[40] = 1; p[41] = p[42] = p[48] = mode
    return bytes(x & 0xFF for x in p)
args = sys.argv[1:]
go, test, shift = "--go" in args, "--test" in args, "--noshift" not in args
mode = int(args[args.index("--mode") + 1]) if "--mode" in args else 0
secs = int(args[args.index("--secs") + 1]) if "--secs" in args else (8 if test else 0)
node = hid_node()
print("hid node:", node, "| temp src:", TEMP, "| power src:", POW)
if test: print("TEST values: 41C 12% 65W 4200MHz mode", mode)
print("example packet:", build(41.5, 12.0, 65.0, 4200, 34.0, mode).hex())
if not go: sys.exit("dry run (add --go)")
if not node: sys.exit("display not found, retrying")
fd = os.open(node, os.O_WRONLY)
c0 = cpu_stat(); e0 = None; t0 = time.time()
if POW:
    try: e0 = float(rd(POW[1], "nan"))
    except ValueError: pass
n = 0; end = time.time() + secs if secs else None
try:
    while end is None or time.time() < end:
        time.sleep(0.2)
        if test: vals = (41.0, 12.0, 65.0, 4200, 34.0)
        else:
            c1 = cpu_stat(); dt = c1[0] - c0[0]; util = 100.0 * (1 - (c1[1] - c0[1]) / dt) if dt else 0.0; c0 = c1
            temp = int(rd(TEMP, "0")) / 1000.0 if TEMP else 0.0
            pw = 0.0
            if POW and e0 == e0 and e0 is not None:
                v = float(rd(POW[1], "nan")); now = time.time()
                if POW[0] == "rapl" and v == v and now > t0: pw = max(0.0, (v - e0) / 1e6 / (now - t0)); e0, t0 = v, now
                elif POW[0] == "hw" and v == v: pw = v / 1e6
            vals = (temp, util, pw, freq_mhz(), mem_util())
        pk = build(*vals, mode); pk = pk[1:] + b"\x00" if shift else pk
        try: os.write(fd, b"\x00" + pk)
        except OSError:
            try: os.close(fd)
            except OSError: pass
            while True:
                time.sleep(2); node = hid_node()
                if node:
                    try: fd = os.open(node, os.O_WRONLY); break
                    except OSError: pass
        n += 1
        if n % 1500 == 1: print("sent", n, "| temp %.1f util %.1f power %.1f mhz %d mem %.1f" % vals, flush=True)
except KeyboardInterrupt:
    pass
os.close(fd); print("stopped after", n, "packets")
