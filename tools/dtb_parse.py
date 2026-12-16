#!/usr/bin/env python3
"""Extract DTB from OpenWrt FIT kernel image and dump its full node/property tree."""
import tarfile, struct, sys, re

FW = r"C:\Users\凉薄\Downloads\BMoS.SA5.3.3.4.bin"
MEMBER = "sysupgrade-beeconmini_seed-ac5/kernel"

FDT_BEGIN, FDT_ENDN, FDT_PROP, FDT_NOP, FDT_END = 1, 2, 3, 4, 9

def u32(v): return struct.pack(">I", v)

def find_dtb(kernel):
    """FIT/DTB blobs start with magic d00dfeed; pick the one that parses as a full DTB."""
    magic = b"\xd0\x0d\xfe\xed"
    cands = []
    i = 0
    while True:
        j = kernel.find(magic, i)
        if j < 0: break
        cands.append(j); i = j + 4
    best = None
    for off in cands:
        try:
            m, total, odt, ost = struct.unpack_from(">IIII", kernel, off)
            if not (m == 0xd00dfeed and 0 < odt < total and 0 < ost < total):
                continue
            if off + total > len(kernel):
                continue
            blob = kernel[off:off+total]
            n, _ = parse(blob)
            # Real board DTB has many nodes; the FIT header tree has only a handful.
            if best is None or len(n) > best[0]:
                best = (len(n), off, blob)
        except Exception:
            pass
    if best is None:
        raise RuntimeError("no valid DTB found")
    return best[1], best[2]

def parse(d):
    magic, total, odt, ost = struct.unpack_from(">IIII", d, 0)
    strb = d[ost:]
    def s(idx):
        e = strb.find(b"\x00", idx)
        return strb[idx:e].decode("utf-8", "replace")
    p = odt; stack = []; nodes = []; props = []
    while p < total:
        tag = struct.unpack_from(">I", d, p)[0]; p += 4
        if tag == FDT_BEGIN:
            e = d.find(b"\x00", p); name = d[p:e].decode("utf-8", "replace")
            p = (e + 1 + 3) & ~3
            stack.append(name)
            nodes.append("/".join(stack))
        elif tag == FDT_ENDN:
            if stack: stack.pop()
        elif tag == FDT_PROP:
            ln, no = struct.unpack_from(">II", d, p); p += 8
            name = s(no); val = d[p:p+ln]; p = (p + ln + 3) & ~3
            props.append(("/".join(stack), name, val))
        elif tag == FDT_NOP:
            pass
        elif tag == FDT_END:
            break
        else:
            raise RuntimeError("bad tag %x at %d" % (tag, p))
    return nodes, props

def fmt(name, val):
    """Best-effort human-readable rendering of a property value."""
    strnames = {"compatible","model","status","label","device_type","name",
                "clock-output-names","clock-names","reset-names","pinctrl-names",
                "io-channel-names","interrupt-names","phy-names"," regulator-name"}
    if name in strnames or (b"\x00" in val and all(32 <= c < 127 or c == 0 for c in val)):
        parts = [x.decode("utf-8","replace") for x in val.split(b"\x00") if x]
        return " ".join('"%s"' % x for x in parts)
    if len(val) % 4 == 0 and len(val) >= 4:
        words = struct.unpack(">%dI" % (len(val)//4), val)
        return "<" + " ".join("0x%08x" % w for w in words) + ">"
    return "[" + " ".join("%02x" % b for b in val) + "]"

def main():
    tf = tarfile.open(FW, "r:")
    kernel = tf.extractfile(MEMBER).read()
    off, dtb = find_dtb(kernel)
    print("DTB offset in FIT kernel:", off, "size:", len(dtb))
    with open(r"C:\Users\凉薄\WorkBuddy\2026-11-23-11-52-26\seed-ac5-adapt\tools\seed-ac5.dtb", "wb") as f:
        f.write(dtb)
    nodes, props = parse(dtb)
    print("nodes:", len(nodes), "props:", len(props))
    out = []
    for path, name, val in props:
        out.append("%s | %s = %s" % (path or "/", name, fmt(name, val)))
    with open(r"C:\Users\凉薄\WorkBuddy\2026-11-23-11-52-26\seed-ac5-adapt\tools\dtb_dump.txt", "w", encoding="utf-8") as f:
        f.write("\n".join(out))
    print("dump written, lines:", len(out))

if __name__ == "__main__":
    main()
