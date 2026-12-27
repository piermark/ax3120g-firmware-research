# AX3120G DSP profiles and USB audio research

**Scope** · Hisense AX3120G (1000) MTK-F · TA034 `For_other_region` · stock and DTS Preferences Patch v1.0.0 (RC1 payloads)

**Does DTS TruVolume HD run on this soundbar?** All 14 VX profiles in the files examined mark its processing block as bypassed. Six also set an internal enable flag. That flag alone cannot establish that audio passes through the block. No live trace or listening test has confirmed activation.

TruVolume HD adjusts perceived loudness as the sound changes. A codec such as ALAC or Opus encodes or decodes audio. TruVolume HD works on the sound level, so there is no TruVolume audio track to select. The DRC setting in the soundbar menu is a separate control. See [DTS’s description of TruVolume HD](https://consumer.dts.com/professional-home-solutions/).

## What the patch changes

The [preferences patch](implementation.md) restores Virtual:X, Neural:X, DCL and DRC after a normal power cycle. The owner reported this on one Italian unit. The patch adds no decoder, EQ control or TruVolume switch. **Existing RC1 users do not need to reinstall anything.**

Eight audio files compared by SHA-256 match between the original and patched images. The application itself differs as expected. Identical configuration files can still produce different results when the application selects a different profile or restores a different preference.

| Question | Evidence in TA034 | Still to verify |
| --- | --- | --- |
| Can I adjust 12 bands? | Some channel slots specify 12 bands. | An editable user EQ and the physical channel map |
| Can I turn down only the subwoofer? | Gain blocks contain 16 values each. | Which output drives the wireless subwoofer and how its level is controlled |
| Does Surround change dialogue processing? | The two VX groups use different Dialog Clarity flags. | Which profile runs on a given source and whether this difference is audible |
| Can USB play ALAC or Opus? | FFmpeg decoder entries and GStreamer media types are present. | End-to-end playback on the soundbar |

## 1. How to read the audio configuration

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

## 2. All 39 pages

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

## 3. TruVolume HD and dialogue clarity

For each `ELE_DTS_TvHd_*` element, inspect the element-level `bypass` field first. Then read `PARA_DTS_TVOLHD_LOUDNESS_CONTROL_ENABLE_I32` (`0x00130000`) within that same element. The two fields answer different questions.

| VX presets, counting both Surround states | Pages | Block bypass | Internal enable |
| --- | ---: | ---: | ---: |
| Music, Game, Sport | 6 | 1 | 1 |
| Movie, News, Night, AI | 8 | 1 | 0 |

**Example.** In `music_VX_Sur_on` the internal switch is on, but the profile tells the system to skip the block. In `movie_VX_Sur_on` the switch is off and the block is also skipped. Neither case demonstrates active leveling. The remaining 25 pages contain no instance of this particular element. Other dynamics processing may still affect volume.

A separate SoundX parameter, `PARA_DTS_SOUNDX_TSHD2_HORIZ_DIALOGCLARITY_ENABLE_I32` (`0x00100028`), is 1 in all seven VX Surround-on pages and 0 in all seven VX Surround-off pages. This is a plausible reason to compare dialogue on the two settings. It does **not** establish that the same behavior occurs with Virtual:X disabled or that DCL controls this flag.

## 4. Equalization and channel gain

All 35 preset pages contain one `ELE_EQ_*` element with `bypass : 0`. Each includes 16 slots for the band count (`0x0007a000`) and a separate channel-enable mask expressed as 16 values (`0x0007c000`). The generic pool default is five bands per slot. The actual pages override it.

- Slots 0, 1, 2, 8 and 9 specify 12 bands in all 35 preset pages.
- Slot 15 specifies 10 bands in 28 pages and 8 bands in seven pages.
- A configured band count does not establish a flat response, a specific set of center frequencies or an editable graphic EQ.

Each preset page contains two gain elements. Three special pages contain one each, for a total of 73. `PARA_GAIN_CONTROL_SET_GAIN` (`0x00050000`) stores 16 values per element. These are internal processing slots. A slot number alone cannot identify a speaker or a gain in dB.

**Why this matters for bass:** a dedicated subwoofer trim would require tracing the channel routing through mixing, filtering and output. The low-frequency effects (LFE) channel in a soundtrack and the physical subwoofer output are different concepts. Stereo material can produce substantial subwoofer output even without a discrete LFE track. No independent subwoofer trim has been demonstrated here.

## 5. USB audio candidates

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

## 6. Reproduce the configuration checks

Use an independently obtained copy of TA034 `For_other_region`. Work on extracted files on a computer. The following Python 3 check reads the configuration and does not communicate with a soundbar. Save it as `check_pages.py` and run `python3 check_pages.py /path/to/res/ppc_cfg/page_list.cfg` with assertions enabled. The expected counts apply only to this sample.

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
```

### Reference fingerprints

The two system images differ. The individual configuration and library hashes below match across both images. SHA-256 identifies the samples and does not certify hardware compatibility.

```text
86fb1cab6405ea955fdd94fba66a1b259520205a84f9ef44fdd39fe16b49c675  stock system.ubi
f59077389f4dfe0468745a69a63f8341a9486134b79879e1d334d44979d05665  RC1 system.ubi

b4698eac846289d3947d722f205da64f02ec05cc58a547e7e127d7d22a8c50bc  /res/ppc_cfg/element_pool.cfg
1dc8037442076c3c6850a6fd6ffe11732de4019c928491c0ee56ec4eacc4e951  /res/ppc_cfg/page_list.cfg
f1c3563937e410e7c8873937080b02a1b98c50b8a4c0bd2974ec94e1ccad417f  /usr/lib/libavcodec.so.59.18.100
55db692140a8228186f698a24c01db0e4e7cf3642a2413fb6df231d4e1d2b69f  /usr/bin/usbin
c7072ae699e370d1b0d3aadb716fb4ad9dc168b80f13d5566406a6ffe93fb666  /usr/lib/gstreamer-1.0/libgstlibav.so
43fb41f7bf2a4dd5838583ef849b94a102bc060c83a0c5fecfdc51c8779a0e18  /usr/bin/mas_thread
4cbef34241237fd228559d4fcd9cc3441089300b58107846df66d52f0c51db10  /usr/lib/libppcmodel.so
1916e7026d85a694fbf3000f9c91000282a833e6e206e89fd93693c54a251446  /usr/lib/libmas2.so
```

## 7. Open research questions

- Which page is selected for stereo PCM over ARC with Virtual:X off? Compare Movie and Music at matched volume, with Surround toggled separately.
- Can a runtime change override the TruVolume bypass? Confirm the active element state before attributing a listening difference to it.
- Which gain stages feed the wireless subwoofer? Trace the routing before proposing an independent trim or editable EQ.
- Can settings be stored per input? First document the current behavior across ARC, Bluetooth and USB.

For playback reports, include model, region, firmware, source, preset, codec and observed result. Omit serial numbers, device addresses and proprietary firmware. These research questions do not change the [v1.0.0 release scope](../RELEASE-v1.0.0.md).

[Hardware validation](validation.md) · [Compatibility](compatibility.md) · [Reverse engineering](reverse-engineering.md)
