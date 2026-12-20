# Which editors read which transparent format

The kit writes three transparent formats for every overlay. They carry the same pixels; pick the one the
user's editor reads.

| Format | File | Notes |
|---|---|---|
| WebM, VP9 with alpha | `16x9/lower-third-01.webm` | Small files. Plays with transparency in Chrome and Edge. None of the editors checked below lists VP9 with alpha |
| PNG sequence | `16x9/lower-third-01-png/lower_third_01_0001.png …` | Works almost everywhere. Import the first file as an image sequence at 30 fps |
| Apple ProRes 4444 MOV | `16x9/lower-third-01.mov` (only with `--mov`) | Large files. DaVinci Resolve lists ProRes 4444 with alpha; Final Cut Pro lists all ProRes versions (see below) |

## What the official documentation says

Checked on 2026-12-03 on the vendors' public pages. "Not listed" means the official list does not name the
format; it may still work through system codecs or plug-ins. "Not checked" means the official page could
not be read, so nothing is claimed.

| Editor | ProRes 4444 with alpha | PNG sequence with alpha | WebM VP9 with alpha | Source |
|---|---|---|---|---|
| DaVinci Resolve 20 (Windows, macOS, Linux) | Yes: ProRes in MOV and MKV, alpha column "4444" | Yes: PNG under "Still and Sequence Formats", alpha "Yes" | Not listed: VP9 is listed for MOV, MP4 and MKV without alpha; WebM is not named | Blackmagic Design, "DaVinci Resolve 20 Supported Formats and Codecs" (July 2025), documents.blackmagicdesign.com/SupportNotes/DaVinci_Resolve_20_Supported_Codec_List.pdf |
| Final Cut Pro for Mac | Yes: "Apple ProRes (all versions)" | PNG is listed as a still-image format; image sequences are not mentioned (not checked) | Not listed | Apple, "Media formats supported in Final Cut Pro for Mac", support.apple.com/guide/final-cut-pro/import-formats-ver2833f855/mac |
| Shotcut | Not checked | Yes: "The image file formats that support an alpha channel are PNG, SVG, and TGA"; images can be opened as an image sequence | Not listed (the FAQ names QuickTime Animation as the video format with alpha) | Shotcut FAQ, shotcut.org/FAQ/ |
| Adobe Premiere Pro | Not checked | Not checked | Not checked | helpx.adobe.com returned "403 Forbidden" to a plain request on 2026-12-03 |
| Adobe After Effects | Not checked | Not checked | Not checked | same as above |
| CapCut desktop | Not checked | Not checked | Not checked | no official format list found |

## What to tell the user

- DaVinci Resolve: use the PNG sequence or `--mov` (ProRes 4444).
- Final Cut Pro: use `--mov` (ProRes 4444).
- Shotcut: use the PNG sequence.
- Premiere Pro, After Effects, CapCut and other editors: this kit has not confirmed their support from
  official pages. Suggest trying `--mov` or the PNG sequence first, and checking that the overlay shows the
  footage underneath (not a black box) before using it in a project.
- Web pages, OBS browser sources and other browser-based players: the WebM.
- When an overlay shows a black or white box instead of transparency, the editor dropped the alpha channel:
  switch to the PNG sequence.

The full-frame parts (intro, outro, chapter cards) are ordinary H.264 MP4 and open in every editor.
