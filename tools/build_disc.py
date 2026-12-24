"""Build a test disc: a NEW copy of the original image with some files changed. The original is only read.

  python tools/build_disc.py NAME       everything finished so far (messages, pictures, ...) -> test_NAME/

Files are written in place and must keep their number of 2 KB sectors (nothing on this disc moves).
Every changed sector gets correct EDC/ECC (tools/cdsector.py); unchanged sectors are copied as they are.
"""
import os
import shutil
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import paths
from cdsector import fix_form1, fix_form2

SECTOR = 2352


def msf(lba):
    a = lba + 150
    bcd = lambda v: (v // 10) << 4 | v % 10
    return bytes((bcd(a // 4500), bcd(a // 75 % 60), bcd(a % 75), 2))


def make_sector(lba, data, last):
    s = bytearray(SECTOR)
    s[0:12] = b"\x00" + b"\xff" * 10 + b"\x00"
    s[12:16] = msf(lba)
    sub = bytes((1, 0, 0x89 if last else 0x08, 0))
    s[16:24] = sub + sub
    s[24:24 + len(data)] = data
    return fix_form1(s)


class Image:
    def __init__(self, path, write=True):
        if write and os.path.abspath(path) == os.path.abspath(paths.BIN):
            raise SystemExit("refusing to open the original disc for writing")
        self.f = open(path, "r+b" if write else "rb")

    def raw(self, lba):
        self.f.seek(lba * SECTOR)
        return bytearray(self.f.read(SECTOR))

    def put(self, lba, sector):
        self.f.seek(lba * SECTOR)
        self.f.write(sector)

    def user(self, lba):
        return bytes(self.raw(lba)[24:24 + 2048])

    def records(self):
        """{path: (lba, size)} for every file (ISO 9660); self.where[path] = (directory sector, record offset)."""
        out = {}
        self.where = {}
        pvd = self.user(16)
        root = pvd[156:156 + 34]

        def walk(rec, path):
            lba, size = struct.unpack_from("<I", rec, 2)[0], struct.unpack_from("<I", rec, 10)[0]
            for k in range((size + 2047) // 2048):
                sec = self.user(lba + k)
                pos = 0
                while pos < 2048 and sec[pos]:
                    n = sec[pos]
                    r = sec[pos:pos + n]
                    name = r[33:33 + r[32]]
                    if name not in (b"\x00", b"\x01"):
                        full = path + "/" + name.decode("ascii").split(";")[0]
                        if r[25] & 2:
                            walk(r, full)
                        else:
                            out[full] = (struct.unpack_from("<I", r, 2)[0], struct.unpack_from("<I", r, 10)[0])
                            self.where[full] = (lba + k, pos)
                    pos += n
        walk(root, "")
        return out

    def write_changed(self, lba, new, old):
        """Write file data `new` at lba, rebuilding only the sectors whose 2048 data bytes differ from `old`
        (keeps each sector's original subheader flags)."""
        n = (len(new) + 2047) // 2048
        count = 0
        for k in range(n):
            a, b = new[k * 2048:(k + 1) * 2048], old[k * 2048:(k + 1) * 2048]
            if a == b:
                continue
            s = self.raw(lba + k)
            s[24:24 + 2048] = a.ljust(2048, b"\0")
            self.put(lba + k, fix_form1(s))
            count += 1
        return count


def build(name, files, log=print):
    out_dir = os.path.join(paths.ROOT, "test_" + name)
    os.makedirs(out_dir, exist_ok=True)
    base = os.path.join(out_dir, "Cobra_" + name)
    shutil.copyfile(paths.BIN, base + ".bin")
    os.chmod(base + ".bin", 0o644)
    open(base + ".cue", "w").write(f'FILE "{os.path.basename(base)}.bin" BINARY\n  TRACK 01 MODE2/2352\n'
                                   f'    INDEX 01 00:00:00\n')
    img = Image(base + ".bin")
    recs = img.records()
    for path, data in files.items():
        lba, size = recs[path]
        old = open(os.path.join(paths.DISCDIR, path.lstrip("/")), "rb").read()
        if len(old) == size // 2048 * 2352 and len(old) != size:      # movie kept as raw sectors
            if len(data) != len(old):
                raise SystemExit(f"{path}: raw size changed")
            n = 0
            for k in range(len(old) // 2352):
                a = data[k * 2352:k * 2352 + 2352]
                if a != old[k * 2352:k * 2352 + 2352]:
                    img.put(lba + k, a); n += 1
        else:
            if (len(data) + 2047) // 2048 != (size + 2047) // 2048:
                raise SystemExit(f"{path} must keep its sector count ({size} -> {len(data)})")
            n = img.write_changed(lba, bytes(data).ljust(len(old), b"\0"), old)
        log(f"{path}: {n} sectors rewritten")
    img.f.close()
    return base + ".cue"


def everything(log=print):
    import messages
    files = dict(messages.build(log))
    for mod in ("pictures", "moviesubs"):
        if os.path.exists(os.path.join(os.path.dirname(os.path.abspath(__file__)), mod + ".py")):
            files.update(__import__(mod).build(files, log))
    return files


if __name__ == "__main__":
    f = {} if "--original" in sys.argv else everything()    # --original: control test, the game as it was
    if "--original" in sys.argv:
        import paths
        f = {"/" + n: open(os.path.join(paths.DISCDIR, n), "rb").read() for n in ("MAINP.EXE", "ACE.EXE")}
    if "--movie" in sys.argv:      # test only: the game program plays movie N first when a new game starts
        n = int(sys.argv[sys.argv.index("--movie") + 1]); e = bytearray(f["/MAINP.EXE"]); o = lambda a: a - 0x80010100 + 0x800
        for a, w in ((0x80016618, 0), (0x80016628, 0), (0x80016630, 0x0C000000 | 0x80037508 >> 2 & 0x3FFFFFF), (0x80016634, 0x34040000 | n)):
            struct.pack_into("<I", e, o(a), w)
        f["/MAINP.EXE"] = bytes(e)
    if "--stage" in sys.argv:      # test only: always start at stage N
        n = int(sys.argv[sys.argv.index("--stage") + 1]); e = bytearray(f["/MAINP.EXE"])
        struct.pack_into("<7I", e, 0x80016618 - 0x80010100 + 0x800, 0x34020000 | n - 1, 0, 0, 0xAF8200D0, 0, 0, 0)
        f["/MAINP.EXE"] = bytes(e)
    if "--stagejump" in sys.argv:  # test only: the game starts at stage (number at 0x801E0000) + 1; poke it from the emulator
        e = bytearray(f["/MAINP.EXE"]); o = 0x80016618 - 0x80010100 + 0x800
        struct.pack_into("<7I", e, o, 0x3C01801E, 0x8C220000, 0, 0xAF8200D0, 0, 0, 0)
        f["/MAINP.EXE"] = bytes(e)
    if "--acemovie" in sys.argv:   # test only: the title program shows movie N in place of the opening
        n = int(sys.argv[sys.argv.index("--acemovie") + 1]); e = bytearray(f["/ACE.EXE"]); o = 0x8004E2D4 - 0x80010100 + 0x800
        e[o:o + 8] = e[o + 8 * n:o + 8 * n + 8]
        old = struct.pack("<I", 0x02602021); i = e.index(old, e.index(b"\\GAME\\FONT16E.TIM;1")); e[i:i + 4] = struct.pack("<I", 0x34040000 | n)
        f["/ACE.EXE"] = bytes(e)
    print(build(sys.argv[1], f))
