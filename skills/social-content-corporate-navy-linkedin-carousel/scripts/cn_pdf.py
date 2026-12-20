"""Read a PDF printed by Chrome/Edge and report what the document post check needs.

inspect(path) -> PdfFacts: page count, every page's MediaBox in points, fonts per
page (embedded or not, ToUnicode present), the text of every page, encryption
and the Info dictionary. set_info(path, title, author) rewrites Title/Author
with an incremental update. Standard library only.
"""

from __future__ import annotations

import re
import zlib
from dataclasses import dataclass, field
from pathlib import Path

OBJ_RE = re.compile(rb"(\d+)\s+(\d+)\s+obj\b")
REF_RE = re.compile(rb"(\d+)\s+(\d+)\s+R")
WHITESPACE = b" \t\r\n\x0c\x00"
DELIMS = b"()<>[]{}/%"


class PdfError(ValueError):
    pass


# ---------------------------------------------------------------- tokenizer

class Name(str):
    pass


@dataclass
class Ref:
    num: int
    gen: int = 0


class Lexer:
    def __init__(self, data: bytes, at: int = 0):
        self.data = data
        self.at = at

    def skip(self) -> None:
        data = self.data
        while self.at < len(data):
            ch = data[self.at]
            if ch in WHITESPACE:
                self.at += 1
            elif ch == 0x25:  # % comment
                end = data.find(b"\n", self.at)
                self.at = len(data) if end < 0 else end + 1
            else:
                break

    def token(self):
        """Next raw token: bytes for keywords and numbers, typed values for the rest."""
        self.skip()
        data = self.data
        if self.at >= len(data):
            return None
        ch = data[self.at:self.at + 1]
        if ch == b"/":
            end = self.at + 1
            while end < len(data) and data[end] not in WHITESPACE and data[end] not in DELIMS:
                end += 1
            raw = data[self.at + 1:end]
            self.at = end
            return Name(re.sub(rb"#([0-9A-Fa-f]{2})", lambda m: bytes([int(m.group(1), 16)]), raw).decode("latin-1"))
        if ch == b"(":
            return self.literal()
        if ch == b"<":
            if data[self.at:self.at + 2] == b"<<":
                self.at += 2
                return b"<<"
            end = data.find(b">", self.at)
            raw = re.sub(rb"[^0-9A-Fa-f]", b"", data[self.at + 1:end])
            self.at = end + 1
            if len(raw) % 2:
                raw += b"0"
            return bytearray(bytes.fromhex(raw.decode("ascii")))
        if data[self.at:self.at + 2] == b">>":
            self.at += 2
            return b">>"
        if ch in (b"[", b"]", b"{", b"}"):
            self.at += 1
            return ch
        end = self.at
        while end < len(data) and data[end] not in WHITESPACE and data[end] not in DELIMS:
            end += 1
        if end == self.at:
            end += 1
        raw = data[self.at:end]
        self.at = end
        return raw

    def literal(self) -> bytearray:
        data, depth, out = self.data, 0, bytearray()
        self.at += 1
        while self.at < len(data):
            ch = data[self.at]
            if ch == 0x5C:  # backslash
                self.at += 1
                nxt = data[self.at:self.at + 1]
                table = {b"n": 10, b"r": 13, b"t": 9, b"b": 8, b"f": 12}
                if nxt in table:
                    out.append(table[nxt])
                    self.at += 1
                elif nxt in (b"\r", b"\n"):
                    self.at += 1
                    if nxt == b"\r" and data[self.at:self.at + 1] == b"\n":
                        self.at += 1
                elif nxt.isdigit():
                    digits = re.match(rb"[0-7]{1,3}", data[self.at:self.at + 3]).group(0)
                    out.append(int(digits, 8) & 0xFF)
                    self.at += len(digits)
                else:
                    out += nxt
                    self.at += 1
                continue
            if ch == 0x28:
                depth += 1
            elif ch == 0x29:
                if depth == 0:
                    self.at += 1
                    return out
                depth -= 1
            out.append(ch)
            self.at += 1
        return out

    def value(self, tok=None):
        tok = self.token() if tok is None else tok
        if tok == b"<<":
            result = {}
            while True:
                key = self.token()
                if key == b">>" or key is None:
                    return result
                result[str(key)] = self.value()
        if tok == b"[":
            items = []
            while True:
                nxt = self.token()
                if nxt == b"]" or nxt is None:
                    return items
                items.append(self.value(nxt))
        if isinstance(tok, bytes) and re.fullmatch(rb"[+-]?\d+", tok):
            save = self.at
            second = self.token()
            if isinstance(second, bytes) and re.fullmatch(rb"\d+", second):
                third = self.token()
                if third == b"R":
                    return Ref(int(tok), int(second))
            self.at = save
            return int(tok)
        if isinstance(tok, bytes) and re.fullmatch(rb"[+-]?(\d+\.?\d*|\.\d+)", tok):
            return float(tok)
        if tok == b"true":
            return True
        if tok == b"false":
            return False
        if tok == b"null":
            return None
        return tok


# ---------------------------------------------------------------- document

class Document:
    def __init__(self, data: bytes):
        if not data.startswith(b"%PDF-"):
            raise PdfError("not a PDF file")
        self.data = data
        self.objects: dict[int, tuple[int, int]] = {}
        for match in OBJ_RE.finditer(data):
            self.objects[int(match.group(1))] = (match.end(), int(match.group(2)))
        for match in re.finditer(rb"(?:^|[\r\n])xref\s*[\r\n]+", data):
            at = match.end()
            while True:
                head = re.match(rb"(\d+)\s+(\d+)\s*[\r\n]+", data[at:at + 40])
                if not head:
                    break
                first, count = int(head.group(1)), int(head.group(2))
                at += head.end()
                for i in range(count):
                    entry = data[at + 20 * i:at + 20 * i + 18].split()
                    if len(entry) == 3 and entry[2] == b"n":
                        hit = OBJ_RE.match(data, int(entry[0]))
                        if hit and int(hit.group(1)) == first + i:
                            self.objects[first + i] = (hit.end(), int(hit.group(2)))
                at += 20 * count
        self._cache: dict[int, object] = {}
        self.trailer = self._trailer()
        self._load_object_streams()

    def _trailer(self) -> dict:
        trailer: dict = {}
        for match in re.finditer(rb"trailer\s*<<", self.data):
            lexer = Lexer(self.data, match.end() - 2)
            found = lexer.value()
            for key, value in found.items():
                trailer[key] = value
        if not trailer:
            for num in sorted(self.objects):
                obj = self.get(num)
                if isinstance(obj, dict) and obj.get("Type") == "XRef":
                    trailer.update({k: v for k, v in obj.items() if k in ("Root", "Info", "Encrypt", "ID")})
        return trailer

    def _load_object_streams(self) -> None:
        for num in list(self.objects):
            obj = self.get(num)
            if isinstance(obj, dict) and obj.get("Type") == "ObjStm":
                body = self.stream(num)
                count, first = int(obj.get("N", 0)), int(obj.get("First", 0))
                header = Lexer(body).data[:first].split()
                for i in range(count):
                    inner = int(header[2 * i])
                    offset = int(header[2 * i + 1])
                    self._cache[inner] = Lexer(body, first + offset).value()

    def get(self, ref):
        if isinstance(ref, Ref):
            ref = ref.num
        if not isinstance(ref, int):
            return ref
        if ref in self._cache:
            return self._cache[ref]
        if ref not in self.objects:
            return None
        at, _ = self.objects[ref]
        value = Lexer(self.data, at).value()
        self._cache[ref] = value
        return value

    def resolve(self, value):
        return self.get(value) if isinstance(value, Ref) else value

    def stream(self, ref) -> bytes:
        num = ref.num if isinstance(ref, Ref) else ref
        at, _ = self.objects[num]
        lexer = Lexer(self.data, at)
        info = lexer.value()
        lexer.skip()
        if self.data[lexer.at:lexer.at + 6] != b"stream":
            return b""
        start = lexer.at + 6
        if self.data[start:start + 2] == b"\r\n":
            start += 2
        elif self.data[start:start + 1] in (b"\n", b"\r"):
            start += 1
        length = self.resolve(info.get("Length"))
        raw = self.data[start:start + length] if isinstance(length, int) else \
            self.data[start:self.data.find(b"endstream", start)]
        filters = info.get("Filter")
        filters = filters if isinstance(filters, list) else [filters] if filters else []
        for name in filters:
            if name == "FlateDecode":
                raw = zlib.decompress(raw)
            else:
                raise PdfError("unsupported stream filter %s" % name)
        return raw

    def pages(self) -> list[dict]:
        root = self.resolve(self.trailer.get("Root"))
        out: list[dict] = []

        def walk(node, inherited):
            node = self.resolve(node)
            if not isinstance(node, dict):
                return
            merged = dict(inherited)
            for key in ("MediaBox", "Resources", "CropBox", "Rotate"):
                if key in node:
                    merged[key] = node[key]
            if node.get("Type") == "Pages":
                for kid in self.resolve(node.get("Kids")) or []:
                    walk(kid, merged)
            else:
                page = dict(node)
                for key, value in merged.items():
                    page.setdefault(key, value)
                out.append(page)

        if isinstance(root, dict):
            walk(root.get("Pages"), {})
        return out


# ---------------------------------------------------------------- fonts and text

def _cmap(data: bytes) -> dict[bytes, str]:
    table: dict[bytes, str] = {}

    def hexes(text: bytes) -> list[bytes]:
        return [bytes.fromhex(h.decode()) for h in re.findall(rb"<([0-9A-Fa-f]+)>", text)]

    def uni(raw: bytes) -> str:
        return raw.decode("utf-16-be", "replace")

    for block in re.findall(rb"beginbfchar(.*?)endbfchar", data, re.S):
        values = hexes(block)
        for src, dst in zip(values[0::2], values[1::2]):
            table[src] = uni(dst)
    for block in re.findall(rb"beginbfrange(.*?)endbfrange", data, re.S):
        for line in re.finditer(rb"<([0-9A-Fa-f]+)>\s*<([0-9A-Fa-f]+)>\s*(\[[^\]]*\]|<[0-9A-Fa-f]+>)", block):
            low, high = bytes.fromhex(line.group(1).decode()), bytes.fromhex(line.group(2).decode())
            width = len(low)
            start, end = int.from_bytes(low, "big"), int.from_bytes(high, "big")
            target = line.group(3)
            if target.startswith(b"["):
                for offset, dst in enumerate(hexes(target)):
                    table[(start + offset).to_bytes(width, "big")] = uni(dst)
            else:
                base = bytes.fromhex(target[1:-1].decode())
                value = int.from_bytes(base, "big")
                for offset in range(min(end - start, 0xFFFF) + 1):
                    table[(start + offset).to_bytes(width, "big")] = uni(
                        (value + offset).to_bytes(len(base), "big"))
    return table


@dataclass
class FontInfo:
    name: str
    subtype: str
    embedded: bool
    to_unicode: bool
    width: int
    cmap: dict = field(default_factory=dict, repr=False)


def _font_info(doc: Document, ref) -> FontInfo:
    font = doc.resolve(ref) or {}
    subtype = str(font.get("Subtype", ""))
    name = str(font.get("BaseFont", "") or font.get("Name", "") or "Type3")
    descriptor = None
    width = 1
    if subtype == "Type0":
        width = 2
        kids = doc.resolve(font.get("DescendantFonts")) or []
        child = doc.resolve(kids[0]) if kids else {}
        descriptor = doc.resolve(child.get("FontDescriptor"))
    elif subtype != "Type3":
        descriptor = doc.resolve(font.get("FontDescriptor"))
    if subtype == "Type3":
        embedded = bool(doc.resolve(font.get("CharProcs")))
    else:
        embedded = bool(descriptor) and any(k in descriptor for k in ("FontFile", "FontFile2", "FontFile3"))
    cmap = {}
    if "ToUnicode" in font:
        try:
            cmap = _cmap(doc.stream(font["ToUnicode"]))
        except (PdfError, zlib.error, KeyError):
            cmap = {}
    return FontInfo(name.split("+")[-1], subtype, embedded, bool(cmap), width, cmap)


def _decode(font: FontInfo | None, raw: bytes) -> str:
    if font is None:
        return ""
    out = []
    step = font.width
    for i in range(0, len(raw) - step + 1, step):
        code = bytes(raw[i:i + step])
        out.append(font.cmap.get(code, ""))
    return "".join(out)


def _page_text(doc: Document, page: dict, cache: dict) -> tuple[str, list[FontInfo]]:
    resources = doc.resolve(page.get("Resources")) or {}
    fonts = doc.resolve(resources.get("Font")) or {}
    used: dict[str, FontInfo] = {}
    for key, ref in fonts.items():
        ident = ref.num if isinstance(ref, Ref) else id(ref)
        if ident not in cache:
            cache[ident] = _font_info(doc, ref)
        used[key] = cache[ident]
    contents = page.get("Contents")
    contents = doc.resolve(contents)
    refs = contents if isinstance(contents, list) else [page.get("Contents")]
    data = b"".join(doc.stream(r) + b"\n" for r in refs if isinstance(r, Ref))
    xobjects = doc.resolve(resources.get("XObject")) or {}
    for ref in xobjects.values():
        obj = doc.resolve(ref)
        if isinstance(obj, dict) and obj.get("Subtype") == "Form":
            inner = doc.resolve(obj.get("Resources")) or {}
            for key, fref in (doc.resolve(inner.get("Font")) or {}).items():
                ident = fref.num if isinstance(fref, Ref) else id(fref)
                if ident not in cache:
                    cache[ident] = _font_info(doc, fref)
                used.setdefault(key, cache[ident])
            data += doc.stream(ref) + b"\n"
    lexer = Lexer(data)
    stack: list = []
    current: FontInfo | None = None
    parts: list[str] = []
    while True:
        tok = lexer.token()
        if tok is None:
            break
        if tok in (b"<<", b"["):
            stack.append(lexer.value(tok))
            continue
        if isinstance(tok, (bytearray, Name)) or (isinstance(tok, bytes) and re.fullmatch(rb"[+-]?[\d.]+", tok)):
            stack.append(tok)
            continue
        op = tok
        if op == b"Tf" and len(stack) >= 2:
            current = used.get(str(stack[-2]))
        elif op in (b"Tj", b"'", b'"') and stack and isinstance(stack[-1], bytearray):
            parts.append(_decode(current, stack[-1]))
        elif op == b"TJ" and stack and isinstance(stack[-1], list):
            for item in stack[-1]:
                if isinstance(item, bytearray):
                    parts.append(_decode(current, item))
                elif isinstance(item, (int, float)) and item < -250:
                    parts.append(" ")
        elif op in (b"Td", b"TD", b"T*", b"Tm", b"ET"):
            parts.append(" ")
        elif op == b"BI":
            end = data.find(b"EI", lexer.at)
            lexer.at = len(data) if end < 0 else end + 2
        stack = []
    return re.sub(r"\s+", " ", "".join(parts)).strip(), list(used.values())


# ---------------------------------------------------------------- report

@dataclass
class PdfFacts:
    pages: int
    boxes: list[tuple[float, float]]
    texts: list[str]
    fonts: list[dict]
    encrypted: bool
    title: str
    author: str
    size_bytes: int


def _info_text(value) -> str:
    if isinstance(value, bytearray):
        raw = bytes(value)
        if raw.startswith(b"\xfe\xff"):
            return raw[2:].decode("utf-16-be", "replace")
        return raw.decode("latin-1", "replace")
    return "" if value is None else str(value)


def inspect(path) -> PdfFacts:
    data = Path(path).read_bytes()
    doc = Document(data)
    cache: dict = {}
    boxes, texts = [], []
    fonts: dict[str, dict] = {}
    for page in doc.pages():
        box = [float(doc.resolve(v)) for v in (doc.resolve(page.get("MediaBox")) or [0, 0, 0, 0])]
        boxes.append((round(box[2] - box[0], 2), round(box[3] - box[1], 2)))
        text, used = _page_text(doc, page, cache)
        texts.append(text)
        for item in used:
            entry = fonts.setdefault(item.name + "/" + item.subtype, {
                "name": item.name, "subtype": item.subtype, "embedded": item.embedded,
                "to_unicode": item.to_unicode})
            entry["embedded"] = entry["embedded"] and item.embedded
    info = doc.resolve(doc.trailer.get("Info")) or {}
    return PdfFacts(len(boxes), boxes, texts, sorted(fonts.values(), key=lambda f: f["name"]),
                    "Encrypt" in doc.trailer, _info_text(doc.resolve(info.get("Title"))),
                    _info_text(doc.resolve(info.get("Author"))), len(data))


def _pdf_string(text: str) -> bytes:
    return b"<FEFF" + text.encode("utf-16-be").hex().upper().encode("ascii") + b">"


def set_info(path, title: str, author: str) -> None:
    """Append an incremental update whose Info dictionary carries Title and Author."""
    path = Path(path)
    data = path.read_bytes()
    doc = Document(data)
    old = doc.resolve(doc.trailer.get("Info")) or {}
    root = doc.trailer.get("Root")
    if not isinstance(root, Ref):
        raise PdfError("PDF has no document catalog")
    starts = re.findall(rb"startxref\s+(\d+)", data)
    if not starts:
        raise PdfError("PDF has no cross-reference table")
    number = max(doc.objects) + 1
    keep = []
    for key in ("Creator", "Producer", "CreationDate", "ModDate"):
        value = doc.resolve(old.get(key))
        if isinstance(value, bytearray):
            keep.append(b"/" + key.encode() + b" " + _pdf_string(_info_text(value)))
    body = b"<< /Title " + _pdf_string(title) + b" /Author " + _pdf_string(author) + b" " + b" ".join(keep) + b" >>"
    if not data.endswith(b"\n"):
        data += b"\n"
    offset = len(data)
    update = b"%d 0 obj\n" % number + body + b"\nendobj\n"
    xref_at = offset + len(update)
    size = max(int(doc.trailer.get("Size", number)), number + 1)
    extra = b""
    if "ID" in doc.trailer and isinstance(doc.trailer["ID"], list):
        extra = b" /ID [" + b" ".join(b"<" + bytes(v).hex().encode() + b">" for v in doc.trailer["ID"]) + b"]"
    xref = (b"xref\n%d 1\n%010d 00000 n \n" % (number, offset)
            + b"trailer\n<< /Size %d /Root %d %d R /Info %d 0 R /Prev %s%s >>\nstartxref\n%d\n%%%%EOF\n"
            % (size, root.num, root.gen, number, starts[-1], extra, xref_at))
    path.write_bytes(data + update + xref)
