"""Remove the user name and the folder path that openNURBS stores in a .3dm, for files that go public.
The text is overwritten at the same length and the two checksums are updated; nothing else in the file changes.
  py p1-site-model/scripts/scrub_3dm.py file.3dm [more files]
build_laser.py and build_3dm.py call scrub() on what they write. Run it by hand on a file saved from Rhino."""
import getpass, os, struct, sys, zlib

FILE_NAME, HISTORY, PROPERTIES = 0x20008027, 0x20008021, 0x10000014

def scrub(path, user=None):
    user = user or getpass.getuser(); b = bytearray(open(path, "rb").read()); size = len(b)
    kind, _ = struct.unpack("<Iq", b[170:182]); assert kind == PROPERTIES, "not the layout this script knows"
    end = 182 + struct.unpack("<q", b[174:182])[0]; i = 182; done = set()
    while i < end:
        kind, n = struct.unpack("<Iq", b[i:i + 12])
        if kind & 0x80000000: i += 12; continue          # a value, with no data after it
        body = bytes(b[i + 12:i + 8 + n]); crc = struct.unpack("<I", b[i + 8 + n:i + 12 + n])[0]
        if kind in (FILE_NAME, HISTORY):
            assert zlib.crc32(body) == crc, "checksum"
            if kind == FILE_NAME:
                k = next(k for k in range(len(body)) if struct.unpack("<I", body[k:k + 4])[0] * 2 + k + 4 == len(body))     # length, then text
                text = body[k + 4:].decode("utf-16le"); name = os.path.basename(path)
                body = body[:k + 4] + (name.rjust(len(text) - 1)[-(len(text) - 1):] + "\0").encode("utf-16le")
            else: body = body.replace(user.encode("utf-16le"), "studio"[:len(user)].ljust(len(user)).encode("utf-16le"))
            b[i + 12:i + 8 + n] = body; b[i + 8 + n:i + 12 + n] = struct.pack("<I", zlib.crc32(body)); done.add(kind)
        i += 12 + n
    assert done == {FILE_NAME, HISTORY} and len(b) == size
    for t in (user, "\\Documents\\"): assert t.encode("utf-16le") not in b, f"{t} is still in the file"
    open(path, "wb").write(b)

if __name__ == "__main__":
    for f in sys.argv[1:]: scrub(f); print("clean", f)
