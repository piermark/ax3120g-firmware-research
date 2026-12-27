# AX3120G DTS Preferences Patch v1.0.0 — Stable Release

**If RC1 is installed, keep it.** This release changes the project designation and documentation. All four extracted images match RC1 byte for byte. The display remains TA034 and the package verifier retains the RC1 label.

## Hardware report

On 27 December 2026 the owner reported a successful TA033 to TA034 USB update on one Italian Hisense AX3120G (1000) MTK-F using the `For_other_region` package. Virtual:X, Neural:X, DCL and DRC retained their selected values after normal power off and on. Audio and HDMI ARC worked. The wireless subwoofer worked after manual re-pairing.

## Reproduction and limits

The repository provides the patch, ARM preferences source and offline tools. Users supply the exact supported TA034 original. Reconstruction uses a verified delta. The regional research tools keep their own version history.

The US/Canada/Mexico/UK port remains experimental and offline only. AX3125H, AX5120G and AX5125H are unsupported. Full mains-disconnection testing, native Atmos and DTS:X regression, factory reset, standby USB diagnostics and recovery remain unverified. Hi-Concerto requires a compatible Hisense TV and remains untested with this build.

Independent community project. Flashing can permanently disable a device. No verified TA033 rollback is available. The MIT license covers project materials only. Vendor firmware is excluded.

[Project and instructions](https://github.com/piermark/ax3120g-firmware-research)
