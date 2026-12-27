# Changelog

## Audio reverse engineering

- Adds [audio reverse engineering](docs/ax3120g-audio-reverse-engineering.md): input decoding and display labels, Surround and Virtual:X profile selection, the SUR level command, Neural:X/DCL/DRC setters, DSP pages, EQ, gain and USB audio candidates. Documentation only, no change to the v1.0.0 payloads.

## DSP profiles and USB audio research

- Adds [DSP profiles and USB audio research](docs/dsp-profiles-and-usb-audio.md): the 39 TA034 processing pages, TruVolume HD bypass flags, EQ and gain slots, and ALAC/Opus USB playback candidates. Documentation only, no change to the v1.0.0 payloads.

## DTS Preferences Patch v1.0.0 — Stable

- Promote the tested RC1 payloads without changing firmware bytes, checksums, tools or historical file names.
- Document the 27 December 2026 hardware report and [model compatibility](docs/compatibility.md).
- Keep regional research versioning independent. See [release notes](RELEASE-v1.0.0.md).

## USB update and reset guide

- Adds `docs/usb-update-and-reset.md`: USB preparation, the owner-confirmed AUX update sequence, preference checks, Hi-Concerto notes and an untested factory reset analysis.
- Records Virtual:X, Neural:X, DCL and DRC retention after a normal power cycle on one unit.

## Regional integration 1.1

- Adds `tools/patch_firmware.py`, a unified entry point for the tested other-region RC1 and an experimental US/Canada/Mexico/UK laboratory image (offline checks only, not for flashing).
- Adds the read-only `tools/regional_research.py` analyzer and the archived linked RC1 module (`tools/rc1-module.json`).
- Documents the regional port methodology and a post-update subwoofer re-pairing note.

## Research package 1.0

- Documents the original Virtual:X startup default and six ARM hook sites.
- Includes archived custom preference assembly and laboratory source.
- Reproduces the archived TA034 For_other_region RC1 image payloads from the exact original archive using a hash-gated sparse XOR delta.
- Adds independent archive identification, readback verification and integration tests.
- Detects the unsupported US/Canada/Mexico/UK variant and documents the differing ARM instructions and image hashes.
- Records the single-device Italian hardware result and explicit remaining limitations.
- Ships no vendor images or libraries and performs no flashing.
