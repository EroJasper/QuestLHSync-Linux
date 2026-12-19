#!/usr/bin/env python3
"""QuestLHSync from a terminal, on Linux: the status, and the dashboard's commands.

  qlhs_ctl.py [--steamvr|--wivrn]                 status once
  qlhs_ctl.py [--steamvr|--wivrn] watch           status every second (Ctrl+C stops)
  qlhs_ctl.py [--steamvr|--wivrn] state           just the state's name; exit code 0 when locked
  qlhs_ctl.py [--steamvr|--wivrn] pause|resume|record-on|record-off|recalibrate

It reads and writes the status the SteamVR driver (status.shm) or questlhsync-xr, the WiVRn/Monado app
(status-xr.shm), maps in the data folder, $XDG_DATA_HOME/QuestLHSync (~/.local/share/QuestLHSync). The layout is
src/common/qlhs_status.h. Without --steamvr or --wivrn it takes whichever of the two is updating.
"""
import ctypes as C
import mmap
import os
import sys
import time

MAGIC, VERSION = 0x53484C51, 2
STATES = ["starting", "no Quest/Frame headset in the runtime", "searching for the headset", "connecting",
          "connected, no camera frames", "fewer than 2 base stations", "acquiring", "LOCKED", "disabled",
          "wired headset: off"]
LOCKED = 7
CMDS = {"pause": 2, "resume": 3, "record-on": 4, "record-off": 5, "recalibrate": 6}
SOURCES = {"--steamvr": ("status.shm", "the SteamVR driver"), "--wivrn": ("status-xr.shm", "questlhsync-xr (WiVRn)")}


class Station(C.Structure):
    _fields_ = [("serial", C.c_char * 32), ("support", C.c_int32), ("anchor", C.c_int32), ("measured", C.c_int32),
                ("pad", C.c_int32), ("last_seen", C.c_double), ("dist", C.c_double)]


class Status(C.Structure):
    _fields_ = [("magic", C.c_uint32), ("version", C.c_uint32), ("seq", C.c_int32), ("state", C.c_int32),
                ("updated", C.c_double), ("hmd", C.c_char * 64), ("hmd_system", C.c_char * 32),
                ("headset", C.c_char * 48), ("headset_addr", C.c_char * 48), ("headset_fw", C.c_char * 48),
                ("cam_fps", C.c_double), ("sight_rate", C.c_double), ("spot_rate", C.c_double),
                ("head_still", C.c_int32), ("pad2", C.c_int32), ("rtt_ms", C.c_double), ("expo_ms", C.c_double),
                ("expo_learned", C.c_int32), ("pad0", C.c_int32), ("nst", C.c_int32), ("pad1", C.c_int32),
                ("st", Station * 8), ("locked", C.c_int32), ("cond", C.c_int32), ("yaw_deg", C.c_double),
                ("t", C.c_double * 3), ("med_deg", C.c_double), ("nfit", C.c_int32), ("paused", C.c_int32),
                ("locked_for", C.c_double), ("lag_cm", C.c_double), ("recording", C.c_int32), ("nlog", C.c_uint32),
                ("log", (C.c_char * 120) * 8), ("cmd_seq", C.c_int32), ("cmd", C.c_int32)]


assert C.sizeof(Status) == 1888, "Status no longer matches src/common/qlhs_status.h"


def data_dir():
    x = os.environ.get("XDG_DATA_HOME")
    return os.path.join(x if x else os.path.expanduser("~/.local/share"), "QuestLHSync")


class Source:
    def __init__(self, flag):
        self.file, self.name = SOURCES[flag]
        self.path = os.path.join(data_dir(), self.file)
        self.m = self.st = None

    def open(self):
        try:
            fd = os.open(self.path, os.O_RDWR)
        except FileNotFoundError:
            return False
        try:
            if os.fstat(fd).st_size < C.sizeof(Status):
                return False
            self.m = mmap.mmap(fd, C.sizeof(Status))
        finally:
            os.close(fd)
        self.st = Status.from_buffer(self.m)
        if self.st.magic != MAGIC or self.st.version != VERSION:
            return False
        return True

    def close(self):
        self.st = None
        if self.m:
            self.m.close()

    def live(self, wait=0.6):
        """the writer is publishing: `updated` moves (the driver and the app publish every 0.25 s or faster)"""
        a = self.st.updated
        end = time.time() + wait
        while time.time() < end:
            time.sleep(0.05)
            if self.st.updated != a:
                return True
        return False


def snapshot(st):
    for _ in range(100):  # the writer's seqlock: odd while it writes
        s = st.seq
        if s & 1:
            time.sleep(0.001)
            continue
        copy = Status.from_buffer_copy(st)
        if st.seq == s:
            return copy
    return Status.from_buffer_copy(st)


def pick(flag):
    """the source to use, and whether it's live"""
    if flag:
        src = Source(flag)
        if not src.open():
            sys.exit("no status from %s (%s): has it run yet?" % (src.name, src.path))
        return src, src.live()
    opened = []
    for f in SOURCES:
        src = Source(f)
        if src.open():
            opened.append(src)
    if not opened:
        sys.exit("no QuestLHSync status in %s: start SteamVR with the driver, or questlhsync-xr" % data_dir())
    live = [s for s in opened if s.live()]
    chosen = live[0] if live else max(opened, key=lambda s: os.path.getmtime(s.path))
    for s in opened:
        if s is not chosen:
            s.close()
    if len(live) > 1:
        print("note: %s and %s are both running; showing %s (pick with --steamvr or --wivrn)" %
              (live[0].name, live[1].name, chosen.name), file=sys.stderr)
    return chosen, bool(live)


def state_name(s):
    return STATES[s.state] if 0 <= s.state < len(STATES) else str(s.state)


def show(src, s, live):
    d = lambda b: b.decode(errors="replace")
    print("from      %s%s" % (src.name, "" if live else "  (NOT UPDATING: is it still running?)"))
    print("state     %s%s%s" % (state_name(s), "  (paused)" if s.paused else "", "  (recording)" if s.recording else ""))
    print("runtime   %s via %s" % (d(s.hmd) or "-", d(s.hmd_system) or "-"))
    print("headset   %s %s  fw %s  rtt %.1f ms" % (d(s.headset) or "-", d(s.headset_addr) or "-", d(s.headset_fw) or "-",
                                                  s.rtt_ms))
    print("cameras   %.0f fps, spots %.0f/s, used %.0f/s%s" % (s.cam_fps, s.spot_rate, s.sight_rate,
                                                              "  head still" if s.head_still else ""))
    print("fit       yaw %+.2f deg  t [%.3f %.3f %.3f]  median %.2f deg  n %d  %s" % (
        s.yaw_deg, s.t[0], s.t[1], s.t[2], s.med_deg, s.nfit,
        ("locked %.0f s" % s.locked_for) if s.locked else "not locked"))
    for i in range(min(s.nst, 8)):
        e = s.st[i]
        seen = "never" if e.last_seen < 0 else "%.1f s ago" % e.last_seen
        print("  %-14s support %3d  %4.2f m  seen %s%s%s" % (d(e.serial), e.support, e.dist, seen,
                                                          "  anchor" if e.anchor else "",
                                                          "  measured" if e.measured else ""))
    n = s.nlog
    lines = [d(s.log[i % 8].value) for i in range(max(0, n - 8), n)]
    if lines:
        print("log")
        for l in lines:
            print("  " + l)


def main():
    args = sys.argv[1:]
    flag = None
    if args and args[0] in SOURCES:
        flag = args.pop(0)
    arg = args[0] if args else "status"
    if arg in ("-h", "--help", "help"):
        print(__doc__)
        return 0
    if arg not in CMDS and arg not in ("status", "watch", "state"):
        sys.exit(__doc__)
    src, live = pick(flag)
    st = src.st
    rc = 0
    if arg in CMDS:
        if not live:
            sys.exit("%s isn't updating its status, so nothing would carry out %s" % (src.name, arg))
        st.cmd = CMDS[arg]
        st.cmd_seq = st.cmd_seq + 1  # after cmd: the writer reads cmd once it sees a new cmd_seq
        print("sent %s to %s" % (arg, src.name))
    elif arg == "watch":
        try:
            last, stale_since = st.updated, None
            while True:
                if st.updated != last:
                    last, stale_since, live = st.updated, None, True
                elif stale_since is None:
                    stale_since = time.time()
                elif time.time() - stale_since > 1.5:
                    live = False
                print("\033[2J\033[H", end="")
                show(src, snapshot(st), live)
                time.sleep(1)
        except KeyboardInterrupt:
            pass
    elif arg == "state":
        s = snapshot(st)
        print(state_name(s) if live else "not running")
        rc = 0 if live and s.state == LOCKED else 1
    else:
        show(src, snapshot(st), live)
    del st
    src.close()
    return rc


if __name__ == "__main__":
    sys.exit(main())
