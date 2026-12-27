# AX3120G audio research · Codecs, Surround, Virtual:X and Neural:X

**Hisense AX3120G (1000) MTK-F · TA034 `For_other_region` · stock and DTS Preferences Patch v1.0.0 (RC1)**

## What changes when you press the button?

**Virtual:X and Neural:X take different paths.** In this build, changing Virtual:X sends the audio service a request that affects profile selection. Changing Neural:X updates the displayed setting, then calls a function that immediately returns. This explains why a saved Neural:X preference can survive power-off without an obvious change in sound.

| Control | What the ARM code does | Practical interpretation |
| --- | --- | --- |
| Surround ON/OFF | Sends command 10 to select a processing profile | Can change several effects at once |
| Surround level | Sends command 16 to adjust two gain entries | `SUR+2` requests about +2 dB on those entries |
| Virtual:X | Sends command 18 and affects profile selection when Surround is on | With Surround off, this selector ignores the Virtual:X flag |
| Neural:X | Updates the preference and calls an empty setter | No direct activation of an upmixer was found |
| DCL and DRC | Both menu setters are empty in this build | Stored values alone cannot establish audible dialogue or compression changes |

**Example for TV and film.** With Movie selected, Surround ON and Virtual:X OFF, the selector requests `movie_dap`. Turning Surround OFF on a non-Atmos stream selects `movie-no-atmos`. This is a plausible reason for a change in spatial impression. The code does not establish that one sounds better, or that turning Virtual:X off disables every other spatial effect.

These results come from static ARM disassembly, ELF tables and configuration files. The single-unit hardware report confirms preference retention. No live DSP trace, speaker-isolation measurement or codec listening test was performed for this study. Addresses refer to this build only. The diagrams and tables describe the traced paths, which other device states can override.

## What the patch changes

The [preferences patch](implementation.md) restores Virtual:X, Neural:X, DCL and DRC after a normal power cycle. The owner reported this on one Italian unit. The patch adds no decoder, EQ control or TruVolume switch. **Existing RC1 users do not need to reinstall anything.**

Fourteen audio files compared by SHA-256 match between the original and patched images. The application itself differs as expected. Identical configuration files can still produce different results when the application selects a different profile or restores a different preference.

## 1. Audio input, decoding and front display

Three questions matter when reading the display. What reached the bar? Which decoder did it select? Which processing profile did it request? A single label rarely answers all three.

| Stage | Evidence | Limits |
| --- | --- | --- |
| Digital input | `/usr/bin/audioin` builds GStreamer pipeline fragments for `mtkalsasrc`, `dataparse`, decoder elements and `mtkalsasink` | The source device and TV may already have converted the audio |
| Dolby | `audioin` formats the `omxatmosdec` fragment at `0x17AC4–0x17ACC`. Its wrapper references `libaudio_decoder_atmos.so` | Loading a Dolby component alone does not prove an Atmos stream |
| DTS | `audioin` formats the `omxdtsxdec` fragment at `0x1845C–0x18470`. Its wrapper references `libaudio_decoder_dtsx.so` | Several DTS stream types can use the same component |
| PCM | The input code references `audio/x-raw` caps at `0x183BC` and `0x1870C` | PCM can come from an upstream decoder |
| Player | `gst_parse_launch` has a call site at `0x17C08`. `/res/.omxregister` lists `omxddpdec`, `omxatmosdec` and `omxdtsxdec` | Registration does not guarantee successful playback |

The input event handler has separate diagnostic strings for AC-3, E-AC-3, DTS and TrueHD, referenced at `0x148D8`, `0x147F8`, `0x149C8` and `0x14888` respectively. It also reads stream metadata for the Dolby and DTS paths. USB file playback uses a separate player, covered in section 8.

### How multiple formats become one label

In `appmainprog`, `guiWrapperMusicDecoderFmtSet` starts at `0x10A5DC`. It classifies an incoming record by family, stream type and processing type. `guiWidgetDecoderAudFmtShowProcess` starts at `0xF645C` and uses the jump table at `0xF65AC`. The numbers below are internal display codes, not HDMI codec IDs.

| Code | Display string or action | Observed classifier logic |
| ---: | --- | --- |
| 0 | `No Support` | Display case present. No normal input assignment inferred here |
| 1 | `DOLBY ATMOS` | Family 2, processing type 1 |
| 2, 6 | `DOLBY SURROUND` | Family 2, processing type 2. Stream type 3 selects code 6 |
| 3 | `DOLBY AUDIO` | Family 2, other processing type, stream type 0–2 |
| 4 | `PCM` | Family 1 |
| 5 | `MPCM` | Family 2, other processing type, stream type 3 |
| 7 | `DTS` | Family 3, stream type 1–31 |
| 8 | `DTS-HD` | Family 3, stream type 32–511 |
| 9 | `DTS-X` | Family 3, stream type 512–4096 |
| 10 | No-signal handling | Diagnostic path rather than a codec label |

The classifier sends an Atmos flag of 1 only for code 1 at `0x10A818–0x10A834`. The display path is also subject to source and UI-state checks. **A `DOLBY AUDIO` label alone cannot distinguish Dolby Digital from Dolby Digital Plus.** Likewise, the `DOLBY SURROUND` label does not directly report the user’s SURR toggle.

## 2. Surround and Virtual:X profile selection

### Command trail

The controller uses `appmainprog` to send requests to `mas_thread`. The MAS dispatch table starts at `0x1141C`. Addresses in separate files refer to separate address spaces. Executable addresses are ARM virtual addresses. Shared-library addresses below are relative to the ELF image base.

| Request | Command | Application instruction loading command ID | MAS handler |
| --- | ---: | --- | --- |
| Surround mode | 10 | `0x38884` | `0x13384` |
| Surround level | 16 | `0x38BE4` | `0x12CF4` |
| Virtual:X | 18 | `0x38D04` | `0x1323C` |
| Atmos flag | 22 | `0x38FA0` | `0x137C8` |

The Virtual:X menu calls `guiWrapperMusicVirtualXSet` at `0xF9924`. The music wrapper stores the flag at offset `+127` and can call `mas_set_virtual_x_ipc` at `0x10A274`. A second call site exists at `0x10B6D0`. Looking only at the similarly named `guiWrapperDtsVirtualXSet` would miss this path.

### Selection rule recovered from the handlers

The state block at `0x2D818` in `mas_thread` stores the VX flag at +1, Surround at +2, level at +3, EQ at +4 and Atmos at +10. For the seven normal presets, let `q` be 0 through 6 in Movie, Music, Game, News, Sport, Night, AI order.

| Surround | Virtual:X | Atmos flag | Page index | Movie example |
| --- | --- | --- | --- | --- |
| OFF | Either | 1 | q | `movie-atmos` |
| OFF | Either | 0 | q + 28 | `movie-no-atmos` |
| ON | OFF | Either | q + 14 | `movie_dap` |
| ON | ON | Either | q + 7 | `movie_VX_Sur_on` |

The decisive branches are at `0x132C0–0x13358` and `0x13404–0x1349C`. The EQ and Atmos handlers repeat the same choice at `0x1354C–0x135E4` and `0x13840–0x138F8`. These branches govern post-processing. They do not show that Surround ON discards Atmos metadata or disables a decoder.

**Unexpected result.** The seven VX Surround-off pages exist in the configuration, but the four traced handlers never select their indices 21–27 for normal EQ values. Their names alone are insufficient evidence that they run. Other initialization, test or service paths remain possible.

The controller converts index `i` to a one-based mode by adding 2, then adding another 2 for indices 21–27 or 3 for indices 28–34. See `mas_thread` at `0x12CB0` and the inlined calculation at `0x13428`. In `libppcmodel.so`, `ppcModeToAudioMode` at `0x1CE74` converts modes 1–32 to one-hot masks and modes 33–64 to `0x80000000 + mode - 32`. Thus Movie with Surround ON and VX OFF uses index 14, mode 16 and key `0x00008000`. The file’s `page_id` is a separate identifier.

## 3. What SUR +2 actually adjusts

The display routine at `0xF0524` maps raw values 0–10 to −5 through +5. `guiWidgetSurVolModeProcess` reads the level at offset +70. The toggle handler at `0xF2D88` reads a different byte at +68.

The MAS level handler rejects values above 10, stores the raw index and calls the parameter routine with selector 1 at `0x12D4C`. In `0x12688–0x12708` the routine selects a page-specific gain element and copies the same gain coefficient into two consecutive 64-bit fields. The 16-value payload starts at object offset +40. Writes at +64 and +72 therefore correspond to **slots 3 and 4**, counting from zero. The write at +160 follows a separate condition.

| Display | Raw index | Coefficient | Gain relative to center |
| --- | ---: | ---: | ---: |
| −5 | 0 | 37,738,087 | −5 dB |
| −2 | 3 | 53,306,465 | −2 dB |
| 0 | 5 | 67,108,864 | 0 dB |
| +2 | 7 | 84,485,054 | +2 dB |
| +5 | 10 | 119,338,311 | +5 dB |

The coefficient table starts at file offset `0xB2A0` in `mas_thread`. All eleven values fit `20 × log10(coefficient / 2²⁶)` within 0.001 dB. The gain-element ID table starts at file offset `0xB210`. The code reapplies the stored level after profile changes through `0x12A58`.

**What this does and does not establish.** The +2 setting scales the selected entries by approximately 1.259 in amplitude. It does not raise the entire soundbar by 2 dB. Physical routing, downstream mixing, limiter behavior and the acoustic result remain unmeasured. Assigning these slots to height drivers, rear speakers or the subwoofer would require additional evidence.

## 4. Neural:X, DCL and DRC

The following three menu calls update stored fields and then enter identical 32-byte functions. Each function sets up a stack frame, stores its argument locally, executes a no-op and returns. None calls another function, writes persistent audio state or sends an IPC request.

| Preference | Stored field | Call site | Setter in `appmainprog` |
| --- | ---: | --- | --- |
| DRC | +48 | `0xF9870` | `guiWrapperDtsDrcLvlSet` at `0x1004C8` |
| DCL | +52 | `0xF98AC` | `guiWrapperDtsDclLvlSet` at `0x1004E8` |
| Neural:X | +56 | `0xF98E8` | `guiWrapperDtsNeuralXSet` at `0x100508` |

The same instruction sequences appear in both stock and RC1. The patch inserts its save branches immediately after these calls. **The patch preserves a value even if the original setter does nothing with it.**

The element catalog spells the Neural:X candidate `Nerualx` and assigns type `0x0081` with an upmix parameter. None of the 39 pages instantiates that type. This reinforces the result for the visible Neural:X toggle. It does not exclude upmixing inside a decoder or another processing element.

For DCL and DRC the decoder evidence is different. `audioin` references `dialog-control` and `drc-percent` while preparing DTS decoder options at `0x1843C` and `0x1841C`. `libaudio_decoder_dtsx.so` references dialog-control and DRC APIs. A separate decoder or startup path may use those capabilities. No connection from the three empty menu setters to these decoder parameters was established.

### Listening check

Use a familiar passage with a centered voice and background ambience. Keep source, soundtrack, EQ and master level fixed. Compare one setting at a time and allow any brief mute to finish.

1. With Surround ON and Virtual:X OFF, compare SUR 0 and SUR +2. Listen for the balance of ambience against speech.
2. Return to SUR 0. Keep Surround ON and compare Virtual:X OFF and ON. The selector now changes between DAP and VX pages.
3. With Surround OFF and a non-Atmos source, repeat the Virtual:X comparison. The traced selector stays on the same page.
4. Hold all other settings constant and toggle Neural:X. A lack of audible change is consistent with the empty setter. Listening alone cannot establish the active DSP page.

## 5. DSP configuration and page inventory

The DSP configuration describes processing **pages**. Each page lists elements, their routing, bypass flags and parameters. A page is an internal configuration. The listener sees a smaller set of presets.

| File in the extracted filesystem | Useful evidence |
| --- | --- |
| `/usr/bin/appmainprog` | Separate IPC references for EQ mode, bass level, Bass Boost, Surround mode and Surround volume |
| `/usr/lib/libmas2.so` | `mas_ppc_set_eq_mode` |
| `/usr/bin/mas_thread` | Configuration path `/res/ppc_cfg` |
| `/usr/lib/libppcmodel.so` | Reference to `page_list.cfg` |
| `/res/ppc_cfg/element_pool.cfg` | Definitions for 28 element types, parameter IDs and defaults |
| `/res/ppc_cfg/page_list.cfg` | 39 pages for platform 8518, including page-specific values |

These references identify the components to inspect. They do not establish the active processing path for a particular TV, HDMI stream or USB file.

### All 39 pages

The file contains five groups of seven presets and four special pages. Names below preserve the firmware’s exact spelling, including `sport-no-atoms`. The columns describe internal labels. They do not establish which codec selects each page.

| Preset | Atmos | VX, Surround on | VX, Surround off | Dolby Audio Processing | No Atmos |
| --- | --- | --- | --- | --- | --- |
| Movie | `movie-atmos` | `movie_VX_Sur_on` | `movie_VX_sur_off` | `movie_dap` | `movie-no-atmos` |
| Music | `music-atmos` | `music_VX_Sur_on` | `music_VX_sur_off` | `music_dap` | `music-no-atmos` |
| Game | `game-atmos` | `game_VX_sur_on` | `game_VX_sur_off` | `game_dap` | `game-no-atmos` |
| News | `news-atmos` | `news_VX_sur_on` | `news_VX_sur_off` | `news_dap` | `News-no-atmos` |
| Sport | `sport-atmos` | `sport_VX_sur_on` | `sport_VX_sur_off` | `sport_dap` | `sport-no-atoms` |
| Night | `night-atmos` | `night_VX_sur_on` | `night_VX_sur_off` | `night_dap` | `night-no-atmos` |
| AI | `ai-atmos` | `Ai_VX_sur_on` | `ai_VX-sur-off` | `ai_dap` | `AI-no-atmos` |

The four other pages are `bypass`, `8-1-power`, `normal_test` and `dts_x_cert`. Their presence provides no evidence of a user-accessible service mode.

## 6. TruVolume HD and dialogue clarity

**Does DTS TruVolume HD run on this soundbar?** All 14 VX profiles in the files examined mark its processing block as bypassed. Six also set an internal enable flag. That flag alone cannot establish that audio passes through the block. No live trace or listening test has confirmed activation.

TruVolume HD adjusts perceived loudness as the sound changes. A codec such as ALAC or Opus encodes or decodes audio. TruVolume HD works on the sound level, so there is no TruVolume audio track to select. The DRC setting in the soundbar menu is a separate control. See [DTS’s description of TruVolume HD](https://consumer.dts.com/professional-home-solutions/).

For each `ELE_DTS_TvHd_*` element, inspect the element-level `bypass` field first. Then read `PARA_DTS_TVOLHD_LOUDNESS_CONTROL_ENABLE_I32` (`0x00130000`) within that same element. The two fields answer different questions.

| VX presets, counting both Surround states | Pages | Block bypass | Internal enable |
| --- | ---: | ---: | ---: |
| Music, Game, Sport | 6 | 1 | 1 |
| Movie, News, Night, AI | 8 | 1 | 0 |

**Example.** In `music_VX_Sur_on` the internal switch is on, but the profile tells the system to skip the block. In `movie_VX_Sur_on` the switch is off and the block is also skipped. Neither case demonstrates active leveling. The remaining 25 pages contain no instance of this particular element. Other dynamics processing may still affect volume.

A separate SoundX parameter, `PARA_DTS_SOUNDX_TSHD2_HORIZ_DIALOGCLARITY_ENABLE_I32` (`0x00100028`), is 1 in all seven VX Surround-on pages and 0 in all seven VX Surround-off pages. The four selectors in section 2 never request the VX Surround-off group, so toggling Surround does not directly compare those two groups. It does **not** establish that the same behavior occurs with Virtual:X disabled or that DCL controls this flag.

## 7. Equalization and channel gain

All 35 preset pages contain one `ELE_EQ_*` element with `bypass : 0`. Each includes 16 slots for the band count (`0x0007a000`) and a separate channel-enable mask expressed as 16 values (`0x0007c000`). The generic pool default is five bands per slot. The actual pages override it.

- Slots 0, 1, 2, 8 and 9 specify 12 bands in all 35 preset pages.
- Slot 15 specifies 10 bands in 28 pages and 8 bands in seven pages.
- A configured band count does not establish a flat response, a specific set of center frequencies or an editable graphic EQ.

Each preset page contains two gain elements. Three special pages contain one each, for a total of 73. `PARA_GAIN_CONTROL_SET_GAIN` (`0x00050000`) stores 16 values per element. These are internal processing slots. A slot number alone cannot identify a speaker or a gain in dB.

**Why this matters for bass:** a dedicated subwoofer trim would require tracing the channel routing through mixing, filtering and output. The low-frequency effects (LFE) channel in a soundtrack and the physical subwoofer output are different concepts. Stereo material can produce substantial subwoofer output even without a discrete LFE track. No independent subwoofer trim has been demonstrated here.

## 8. USB audio candidates

The application checks `.m4a` and `.ogg` in its file handling code. The original ARM application references these strings at virtual addresses `0x8905C` and `0x890A4`. The USB player `/usr/bin/usbin` contains a GStreamer `playbin` pipeline targeting the main ALSA device.

| Candidate | Container to test | GStreamer type in `libgstlibav.so` | FFmpeg decoder table entry → descriptor |
| --- | --- | --- | --- |
| Apple Lossless | M4A | `audio/x-alac` | `0xA8E2D0` → `0xA756F0` |
| Opus | Ogg | `audio/x-opus` | `0xA8E3C0` → `0xA8EB98` |

The table entry is a **file offset** in `/usr/lib/libavcodec.so.59.18.100`. The descriptor is an **ELF virtual address**. The FFmpeg build string includes `--disable-libopus`, which concerns the external library. A separate native Opus decoder entry is present. GStreamer may still skip a decoder or fail to select a compatible pipeline. USB findings say nothing about Bluetooth codec negotiation.

### Playback check without a firmware update

Use a separate FAT32 drive containing only audio files. Leave out update files and service commands. Select USB playback at a low listening volume.

1. Start with a known-good stereo PCM WAV file. Use the same short recording at 48 kHz for every comparison.
2. Compare AAC and ALAC in separate `.m4a` files. Compare Vorbis and Opus in separate `.ogg` files. Encode the files properly. Renaming an extension does not convert audio.
3. Check the actual codec on a computer, for example with `ffprobe -v error -select_streams a:0 -show_entries stream=codec_name,sample_rate,channels -of default=nw=1 FILE`.
4. Record whether each file appears, starts, plays completely and advances normally. A player may silently skip an unsupported file. Test one candidate at a time if the display is ambiguous.

If AAC plays and ALAC fails, the extension alone cannot explain the failure. If both fail, check file discovery and container handling before drawing conclusions about the decoder. Successful playback alone cannot prove bit-perfect output.

## 9. Reproduce the configuration checks

Use an independently obtained copy of TA034 `For_other_region`. Work on extracted files on a computer. The following Python 3 check reads configurations and selected ARM instructions and does not communicate with a soundbar. Save it as `check_pages.py` and run `python3 check_pages.py res/ppc_cfg/page_list.cfg usr/bin/mas_thread usr/bin/appmainprog res/ppc_cfg/element_pool.cfg` from the extracted filesystem root with assertions enabled. The expected counts apply only to this sample.

```python
from collections import Counter
from pathlib import Path
import re
import sys

cfg = Path(sys.argv[1]).read_text()
pages = re.split(r"(?m)^\s*page_name\s*:\s*", cfg)[1:]
tv, bands, gains, clarity = [], [], [], []

def values(block, key):
    raw = re.search(r"\{" + key + r",\s*(\d+),\s*([^}]+)\}", block)
    nums = tuple(map(int, raw[2].split(",")))
    assert len(nums) == int(raw[1])
    return nums

for page in pages:
    name = page.split()[0]
    for block in re.split(r"(?m)^\s*name\s*:\s*", page)[1:]:
        kind = block.split()[0]
        bypass = int(re.search(r"bypass\s*:\s*(\d+)", block)[1])
        if kind.startswith("ELE_DTS_TvHd_"):
            tv.append((bypass, values(block, "0x00130000")[0]))
        if kind.startswith("ELE_EQ_"):
            assert bypass == 0
            bands.append(values(block, "0x0007a000"))
        if kind.startswith("ELE_GAIN_"):
            gains.append(values(block, "0x00050000"))
        if kind.startswith("ELE_SOUNDX_"):
            clarity.append((name.lower().endswith("on"),
                            values(block, "0x00100028")[0]))

assert len(pages) == 39
assert Counter(tv) == {(1, 1): 6, (1, 0): 8}
assert Counter(clarity) == {(True, 1): 7, (False, 0): 7}
assert len(bands) == 35 and len(gains) == 73
assert all(len(row) == 16 for row in bands + gains)
assert all(row[i] == 12 for row in bands for i in (0, 1, 2, 8, 9))
assert Counter(row[15] for row in bands) == {10: 28, 8: 7}
print("TA034 page checks passed")

import math
import struct
mas = Path(sys.argv[2]).read_bytes()
app = Path(sys.argv[3]).read_bytes()
pool = Path(sys.argv[4]).read_text()

def word(data, addr):
    return struct.unpack_from("<I", data, addr - 0x10000)[0]

def target(data, addr):
    opcode = word(data, addr)
    assert opcode & 0x0e000000 == 0x0a000000
    delta = (opcode & 0xffffff) << 2
    return addr + 8 + (delta if delta < 0x2000000 else delta - 0x4000000)

for site, dest in [(0xf9870, 0x1004c8), (0xf98ac, 0x1004e8),
                   (0xf98e8, 0x100508), (0xf9924, 0x10a184)]:
    assert target(app, site) == dest

for dest in (0x1004c8, 0x1004e8, 0x100508):
    assert [word(app, dest + 4*i) for i in range(8)] == [
        0xe52db004, 0xe28db000, 0xe24dd00c, 0xe50b0008,
        0xe320f000, 0xe28bd000, 0xe49db004, 0xe12fff1e]

for cmd, dest in [(10, 0x13384), (16, 0x12cf4), (18, 0x1323c), (22, 0x137c8)]:
    dispatch = word(mas, 0x1141c + 4*cmd)
    assert target(mas, dispatch + 16) == dest

assert "Nerualx" in pool and "0x0081" in pool
assert not re.search(r"\bid\s*:\s*0x0081[0-9a-f]{4}", cfg, re.I)
by_mode = {int(re.search(r"\bmode\s*:\s*(0x\w+)", p)[1], 16): p for p in pages}
assert len(by_mode) == 39
for idx in range(35):
    mode = idx + 2 + (3 if idx >= 28 else 2 if idx >= 21 else 0)
    key = 1 << (mode-1) if mode <= 32 else 0x80000000 + mode - 32
    page = by_mode[key]
    gain_id = word(mas, 0x1b210 + 4*idx)
    assert f"id : 0x{gain_id:08x}" in page
    assert gain_id >> 16 == 5

for level in range(-5, 6):
    raw = struct.unpack_from("<Q", mas, 0xb2a0 + 8*(level+5))[0]
    db = 20 * math.log10(raw / 2**26)
    assert abs(db - level) < 0.001
print("35 page/gain pairs, 11 level coefficients and ARM checks passed")
```

### Reference fingerprints

The two system images differ. The individual configuration and library hashes below match across both images. SHA-256 identifies the samples and does not certify hardware compatibility.

```text
86fb1cab6405ea955fdd94fba66a1b259520205a84f9ef44fdd39fe16b49c675  stock system.ubi
f59077389f4dfe0468745a69a63f8341a9486134b79879e1d334d44979d05665  RC1 system.ubi
71e27e8a22808861448b1a2289d9e4dc470f4372740364ce9ca685fcaaee2a07  stock /usr/bin/appmainprog
a2bb68a19d6e4fff814967baa8e8e16959ce9d9d4c25a2fce5a2a16d30ef0ac4  RC1 /usr/bin/appmainprog

b4698eac846289d3947d722f205da64f02ec05cc58a547e7e127d7d22a8c50bc  /res/ppc_cfg/element_pool.cfg
1dc8037442076c3c6850a6fd6ffe11732de4019c928491c0ee56ec4eacc4e951  /res/ppc_cfg/page_list.cfg
f1c3563937e410e7c8873937080b02a1b98c50b8a4c0bd2974ec94e1ccad417f  /usr/lib/libavcodec.so.59.18.100
55db692140a8228186f698a24c01db0e4e7cf3642a2413fb6df231d4e1d2b69f  /usr/bin/usbin
c7072ae699e370d1b0d3aadb716fb4ad9dc168b80f13d5566406a6ffe93fb666  /usr/lib/gstreamer-1.0/libgstlibav.so
43fb41f7bf2a4dd5838583ef849b94a102bc060c83a0c5fecfdc51c8779a0e18  /usr/bin/mas_thread
4cbef34241237fd228559d4fcd9cc3441089300b58107846df66d52f0c51db10  /usr/lib/libppcmodel.so
1916e7026d85a694fbf3000f9c91000282a833e6e206e89fd93693c54a251446  /usr/lib/libmas2.so
0ba37850ded88d7bfe0f08b82b69a640a2782e93b925553c7479d46d88472834  /usr/bin/audioin
d8889c254329f73efd24e1d65df060aa78bb745839beedc47a6867557cc62bac  /res/.omxregister
5b394426e269b4b64d59786ecabf4df7f3e30828ae4532b45e2d81460c7105af  /usr/lib/bellagio/libomxatmosdec.so
8ce8b9ba32b8dfe93d7a3b9d658015bf8bee3f5948e347a4bc5255f1527cfeee  /usr/lib/bellagio/libomxdtsxdec.so
3b7241024c2c16c005e29447bc623eb99501eb851ccad6e19b98206e1fd69abf  /usr/lib/libaudio_decoder_atmos.so
dcee1ca58496b3005e2f75088d640355d2746b0cbbcb4ab2d8e459e56de459f0  /usr/lib/libaudio_decoder_dtsx.so
```

## 10. Open research questions

- Can a live trace confirm the predicted page for stereo PCM over ARC with Virtual:X off? Compare Movie and Music at matched volume, with Surround toggled separately.
- Can a runtime change override the TruVolume bypass? Confirm the active element state before attributing a listening difference to it.
- Which gain stages feed the wireless subwoofer? Trace the routing before proposing an independent trim or editable EQ.
- Can settings be stored per input? First document the current behavior across ARC, Bluetooth and USB.

For playback reports, include model, region, firmware, source, preset, codec and observed result. Omit serial numbers, device addresses and proprietary firmware. These research questions do not change the [v1.0.0 release scope](../RELEASE-v1.0.0.md).

[Hardware validation](validation.md) · [Compatibility](compatibility.md) · [Reverse engineering](reverse-engineering.md)

