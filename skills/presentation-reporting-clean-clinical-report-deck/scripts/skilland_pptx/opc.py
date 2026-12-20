"""Open Packaging Conventions: parts, relationships, content types and a reproducible zip.

The same parts always give the same bytes with the same Python build: entries are written in a
fixed order with the 1980-01-01 timestamp and fixed attributes. Pictures are stored without
recompression. content_digest() hashes the uncompressed parts, which stays the same across
Python builds whose zlib differs.
"""

from __future__ import annotations

import hashlib
import os
import tempfile
import zipfile
from pathlib import Path

from .xmlw import CT, NS, REL, XML_DECL, attr

ZIP_DATE = (1980, 1, 1, 0, 0, 0)
STORED_SUFFIXES = (".png", ".jpeg", ".jpg")


class Part:
    def __init__(self, name: str, content_type: str | None, data: bytes = b"") -> None:
        if name.startswith("/"):
            raise ValueError("part names are written without the leading slash")
        self.name = name
        self.content_type = content_type
        self.data = data
        self.rels: list[tuple[str, str, str, bool]] = []

    def add_rel(self, rel_type: str, target: str, external: bool = False) -> str:
        rid = f"rId{len(self.rels) + 1}"
        self.rels.append((rid, rel_type, target, external))
        return rid

    def set_rel(self, rid: str, rel_type: str, target: str, external: bool = False) -> None:
        self.rels.append((rid, rel_type, target, external))

    @property
    def rels_name(self) -> str:
        folder, _, base = self.name.rpartition("/")
        return f"{folder}/_rels/{base}.rels" if folder else f"_rels/{base}.rels"


def rels_xml(rels: list) -> bytes:
    items = []
    for rid, rel_type, target, external in rels:
        mode = ' TargetMode="External"' if external else ""
        items.append(f'<Relationship Id="{rid}" Type="{rel_type}" Target="{attr(target)}"{mode}/>')
    return (XML_DECL + f'<Relationships xmlns="{NS["pr"]}">' + "".join(items) + "</Relationships>").encode("utf-8")


class Package:
    def __init__(self) -> None:
        self.parts: list[Part] = []
        self.root_rels: list[tuple[str, str, str, bool]] = []
        self.defaults: dict[str, str] = {"rels": CT["rels"], "xml": CT["xml"]}

    def add(self, part: Part) -> Part:
        if any(p.name == part.name for p in self.parts):
            raise ValueError(f"duplicate part {part.name}")
        self.parts.append(part)
        return part

    def entries(self) -> list[tuple[str, bytes]]:
        ct = [XML_DECL, f'<Types xmlns="{NS["ct"]}">']
        for ext, mime in self.defaults.items():
            ct.append(f'<Default Extension="{ext}" ContentType="{mime}"/>')
        for p in self.parts:
            if p.content_type:
                ct.append(f'<Override PartName="/{p.name}" ContentType="{p.content_type}"/>')
        ct.append("</Types>")
        out: list[tuple[str, bytes]] = [("[Content_Types].xml", "".join(ct).encode("utf-8")), ("_rels/.rels", rels_xml(self.root_rels))]
        for p in self.parts:
            out.append((p.name, p.data))
            if p.rels:
                out.append((p.rels_name, rels_xml(p.rels)))
        return out

    def to_bytes(self) -> bytes:
        import io

        buffer = io.BytesIO()
        with zipfile.ZipFile(buffer, "w") as zf:
            for name, data in self.entries():
                info = zipfile.ZipInfo(name, date_time=ZIP_DATE)
                info.create_system = 0
                info.external_attr = 0
                stored = name.lower().endswith(STORED_SUFFIXES)
                info.compress_type = zipfile.ZIP_STORED if stored else zipfile.ZIP_DEFLATED
                zf.writestr(info, data, compresslevel=None if stored else 6)
        return buffer.getvalue()

    def save(self, path: Path) -> bytes:
        """Write atomically: a temporary file in the same folder, then replace."""
        data = self.to_bytes()
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        fd, tmp = tempfile.mkstemp(prefix=".tmp-", suffix=".pptx", dir=str(path.parent))
        try:
            with os.fdopen(fd, "wb") as handle:
                handle.write(data)
            os.replace(tmp, path)
        except BaseException:
            try:
                os.unlink(tmp)
            except OSError:
                pass
            raise
        return data

    def content_digest(self) -> str:
        return content_digest_of(self.entries())


def content_digest_of(entries) -> str:
    """SHA-256 over part names and uncompressed bytes, sorted by name."""
    h = hashlib.sha256()
    for name, data in sorted(entries):
        h.update(name.encode("utf-8") + b"\0" + len(data).to_bytes(8, "big") + data)
    return h.hexdigest()


def file_content_digest(path: Path) -> str:
    with zipfile.ZipFile(path) as zf:
        return content_digest_of([(n, zf.read(n)) for n in zf.namelist()])


def core_xml(title: str, creator: str, created: str, language: str, subject: str = "", keywords: str = "") -> bytes:
    def t(tag: str, value: str) -> str:
        return f"<{tag}>{attr(value)}</{tag}>" if value else ""

    return (
        XML_DECL + f'<cp:coreProperties xmlns:cp="{NS["cp"]}" xmlns:dc="{NS["dc"]}" xmlns:dcterms="{NS["dcterms"]}" '
        f'xmlns:dcmitype="{NS["dcmitype"]}" xmlns:xsi="{NS["xsi"]}">'
        + t("dc:title", title) + t("dc:subject", subject) + t("dc:creator", creator) + t("cp:keywords", keywords)
        + t("dc:language", language) + t("cp:lastModifiedBy", creator) + "<cp:revision>1</cp:revision>"
        + f'<dcterms:created xsi:type="dcterms:W3CDTF">{created}</dcterms:created>'
        + f'<dcterms:modified xsi:type="dcterms:W3CDTF">{created}</dcterms:modified></cp:coreProperties>'
    ).encode("utf-8")


def app_xml(application: str, slides: int, notes: int, fmt: str, titles: list) -> bytes:
    parts = "".join(f"<vt:lpstr>{attr(t)}</vt:lpstr>" for t in titles)
    return (
        XML_DECL + f'<Properties xmlns="{NS["ep"]}" xmlns:vt="{NS["vt"]}">'
        f"<TotalTime>0</TotalTime><Words>0</Words><Application>{attr(application)}</Application>"
        f"<PresentationFormat>{attr(fmt)}</PresentationFormat><Paragraphs>0</Paragraphs><Slides>{slides}</Slides>"
        f"<Notes>{notes}</Notes><HiddenSlides>0</HiddenSlides><MMClips>0</MMClips><ScaleCrop>false</ScaleCrop>"
        f'<HeadingPairs><vt:vector size="2" baseType="variant"><vt:variant><vt:lpstr>Slide Titles</vt:lpstr></vt:variant>'
        f'<vt:variant><vt:i4>{len(titles)}</vt:i4></vt:variant></vt:vector></HeadingPairs>'
        f'<TitlesOfParts><vt:vector size="{len(titles)}" baseType="lpstr">{parts}</vt:vector></TitlesOfParts>'
        "<LinksUpToDate>false</LinksUpToDate><SharedDoc>false</SharedDoc><HyperlinksChanged>false</HyperlinksChanged>"
        "<AppVersion>16.0000</AppVersion></Properties>"
    ).encode("utf-8")


__all__ = ["CT", "Package", "Part", "REL", "app_xml", "content_digest_of", "core_xml", "file_content_digest", "rels_xml"]
