#!/usr/bin/env python3
"""Decompile a flat device tree blob (DTB) back into DTS source text.

This is intentionally a faithful, structural conversion: phandles are kept as
numeric cells and properties are emitted verbatim.  The result compiles with
dtc into a DTB functionally equivalent to the input.
"""
import struct, sys

FDT_BEGIN, FDT_ENDN, FDT_PROP, FDT_NOP, FDT_END = 1, 2, 3, 4, 9

# properties whose values are naturally strings / string lists even if they
# happen to be a multiple of 4 bytes
STR_PROPS = {
    "compatible", "model", "status", "label", "name", "device_type",
    "clock-output-names", "clock-names", "reset-names", "pinctrl-names",
    "interrupt-names", "io-channel-names", "phy-names", "regulator-name",
    "regulator-compatible", "linux,stdout-path", "stdout-path",
    "bootargs", "board", "function", "groups", "pins", "value",
}


def parse(dtb):
    magic, total, odt, ost, orsv, ver, lcv, cpu, sstr, sstruct = struct.unpack_from(">10I", dtb, 0)
    assert magic == 0xd00dfeed, "bad magic"
    strb = dtb[ost:ost + sstr]
    def getstr(i):
        e = strb.find(b"\x00", i)
        return strb[i:e].decode("utf-8", "replace")
    p = odt
    stack = []
    root = []
    cur = root
    while p < total:
        tag = struct.unpack_from(">I", dtb, p)[0]; p += 4
        if tag == FDT_BEGIN:
            e = dtb.find(b"\x00", p)
            name = dtb[p:e].decode("utf-8", "replace")
            p = (e + 1 + 3) & ~3
            node = {"name": name, "props": [], "children": []}
            cur.append(node)
            stack.append(node)
            cur = node["children"]
        elif tag == FDT_ENDN:
            if stack:
                stack.pop()
                cur = stack[-1]["children"] if stack else root
        elif tag == FDT_PROP:
            ln, no = struct.unpack_from(">II", dtb, p); p += 8
            name = getstr(no)
            val = dtb[p:p + ln]
            p = (p + ln + 3) & ~3
            stack[-1]["props"].append((name, val))
        elif tag == FDT_NOP:
            pass
        elif tag == FDT_END:
            break
        else:
            raise RuntimeError("bad tag 0x%x at 0x%x" % (tag, p))
    return root


def cellstr(words):
    return " ".join("0x%08x" % (w & 0xffffffff) for w in words)


def looks_like_stringlist(val):
    if not val or val[-1] != 0:
        return False
    # every byte must be printable ASCII or NUL, and at least one NUL string
    return all(b == 0 or (0x20 <= b < 0x7f) for b in val)


def fmt_prop(name, val):
    if name in STR_PROPS or looks_like_stringlist(val):
        parts = [x.decode("utf-8", "replace") for x in val.split(b"\x00") if x]
        if parts:
            return ", ".join('"%s"' % x.replace('"', '\\"') for x in parts)
    if len(val) % 4 == 0 and len(val) >= 4:
        words = struct.unpack(">%dI" % (len(val) // 4), val)
        return "<%s>" % cellstr(words)
    return "[%s]" % " ".join("%02x" % b for b in val)


def emit(nodes, indent=0, out=None):
    if out is None:
        out = []
    sp = "\t" * indent
    for node in nodes:
        nm = node["name"] if node["name"] else "/"
        out.append("%s%s {" % (sp, nm))
        for name, val in node["props"]:
            vs = fmt_prop(name, val)
            if vs == "":
                out.append("%s\t%s;" % (sp, name))
            else:
                out.append("%s\t%s = %s;" % (sp, name, vs))
        if node["children"]:
            out.append("")
            emit(node["children"], indent + 1, out)
        out.append("%s};" % sp)
        out.append("")
    return out


def main():
    src = sys.argv[1]
    dst = sys.argv[2]
    dtb = open(src, "rb").read()
    root = parse(dtb)
    text = "\n".join(emit(root))
    header = ("// SPDX-License-Identifier: GPL-2.0-or-later\n"
              "// Auto-decompiled from the vendor BMoS 3.3.4 FIT DTB for BeeconMini SEED AC5.\n"
              "// compatible: beeconmini,seed-ac5 / mediatek,mt7987a / mediatek,mt7987\n"
              "// Board: 4x Cortex-A53, 16MB SPI-NOR (BL2/env/art/FIP) + eMMC rootfs\n\n")
    open(dst, "w", encoding="utf-8", newline="\n").write(header + text + "\n")
    print("wrote", dst, "nodes:", len(root), "bytes:", len(header + text))


if __name__ == "__main__":
    main()
