# AX3120G DTS Preferences Patch

![Stable v1.0.0](https://img.shields.io/badge/patch-v1.0.0%20stable-green) ![Hardware tested on one unit](https://img.shields.io/badge/hardware-1%20unit%20tested-blue) ![ARMv7](https://img.shields.io/badge/architecture-ARMv7-blue) ![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-blue) ![MIT License](https://img.shields.io/badge/license-MIT-green)

An independent reverse-engineering study of the Hisense AX3120G (1000), MediaTek MTK-F soundbar, and a persistence fix for DTS audio preferences.

**Already running RC1? No reflash is needed.** The four v1.0.0 image payloads are byte-identical to RC1. The verifier still reports `TA034 RC1`. The stable designation covers preference retention on the tested configuration.

[Release notes](RELEASE-v1.0.0.md) · [Build locally](docs/build.md) · [USB guide](docs/usb-update-and-reset.md) · [Compatibility evidence](docs/compatibility.md)

## Check your model first

| Model and package | Status | Evidence |
| --- | --- | --- |
| AX3120G (1000) MTK-F, TA034 `For_other_region` | **Stable v1.0.0** | One Italian unit upgraded from TA033. Exact input hashes required. |
| AX3120G (1000), TA034 US / Canada / Mexico / UK | Experimental | Offline reconstruction only. Do not flash. |
| AX3125H | Unsupported | Separate `spupdate.bin` package |
| AX5120G | Unsupported | Separate `ax5120.ufw` package |
| AX5125H | Unsupported | Separate `spupdate.bin` package |
| Other revisions, models or unknown builds | Unsupported | No validated patch |

The project provides a patch and tools. Obtain the exact original TA034 archive independently. A wrong image can permanently disable the soundbar. No TA033 rollback has been demonstrated.

## Problem
The factory firmware resets DTS Virtual:X to ON and Dialog Control Level (DCL) to 0 at startup. Users should be able to choose their own settings once and retain them.

## Solution
The patch adds a small ARM preferences module to the main executable. It saves and reloads Virtual:X, Neural:X, DCL and DRC; it validates the record before using it and clears it at the existing reset hook. The original default remains the fallback. No new audio-processing algorithm is introduced.

| Component | Status |
| --- | --- |
| Virtual:X / Neural:X / DCL / DRC | Persistence after power off reported working on one physical unit |
| MAS comparison | Original ON/ON/ON vs patched OFF/ON/OFF in emulation |
| Kernel, bootloader, TEE | Byte-identical to the input TA034 package |
| Audio, HDMI ARC and subwoofer | Owner reports normal playback and ARC. Manual re-pairing restored the subwoofer. |
| Dolby Atmos, DTS:X and surround | Full regression tests pending |
| TA033 backup / rollback | Not available or validated |

## Research map

- [USB update on AUX, settings, Hi-Concerto and experimental factory reset](docs/usb-update-and-reset.md)
- [Reverse engineering methodology and regional comparison](docs/reverse-engineering.md)
- [Reproduce RC1 with the offline patcher](docs/build.md)
- [Implementation and ARM hooks](docs/implementation.md)
- [DSP profiles, TruVolume HD, EQ and USB audio research](docs/dsp-profiles-and-usb-audio.md)
- [Audio reverse engineering: codecs, Surround, Virtual:X and Neural:X](docs/ax3120g-audio-reverse-engineering.md)
- [USB update, service and Bluetooth research](docs/platform.md)
- [Validation timeline and limitations](docs/validation.md)
- [ARM preferences source](src/prefs.S)
- [Laboratory adapter](src/lab_adapter.S) and [test harness](src/lab_verify.c)
- [Read-only archive verifier](tools/verify_package.py)
- [Regional integration v1.1](README-INTEGRATION.md): unified entry point, US/CA/MX/UK offline-only port ([methodology](docs/regional-port-v1.1.md))
- [Post-update subwoofer re-pairing note](docs/subwoofer-repairing.md)

## Scope and use
This repository contains research documentation, custom source and verification tools only. It does **not** contain original or modified firmware images, vendor libraries, device dumps, private device identifiers or recordings. The supplied ARM source is the archived laboratory module, associated with the patched application used for the RC1 comparison. The offline patcher reconstructs the exact RC1 image contents from an independently obtained original archive. The full from-source firmware rebuild pipeline is not included. No firmware ZIP is distributed here.

Inspect, build and verify locally (Python 3.10+):
```bash
python3 tools/build_rc1.py inspect /path/to/original.zip
python3 tools/build_rc1.py build /path/to/original.zip /path/to/RC1.zip
python3 tools/verify_package.py /path/to/RC1.zip
```
The verifier never extracts or alters firmware. A matching hash establishes identity with the studied local sample, not a vendor signature or universal compatibility.

## Disclaimer
Independent research, not affiliated with Hisense, MediaTek, DTS or Dolby. Flashing unofficial firmware can permanently damage a device; the original TA033 recovery image has not been recovered. Do not apply these findings to other models, revisions or regions without independent verification.

## License
The custom source, tools, documentation and delta file in this repository are released under the [MIT License](LICENSE). Hisense firmware, vendor libraries and trademarks belong to their respective owners and are not covered by this license.
