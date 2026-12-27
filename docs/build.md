# Reproduce v1.0.0 locally

The patch release preserves the exact RC1 payloads. Keep all RC1 filenames and expect the verifier to print `TA034 RC1`. Check [model compatibility](compatibility.md) before building.

Python 3.10+ (standard library only). Obtain the exact TA034 original archive from an authorized source. No vendor firmware is included or downloaded automatically.

1. Run `python3 tools/build_rc1.py inspect /path/to/original.zip`. The supported row must describe the exact original For_other_region images.
2. Run `python3 tools/build_rc1.py build /path/to/original.zip /path/to/AX3120G-RC1.zip`. The input is never modified; existing output is never overwritten.
3. Run `python3 tools/verify_package.py /path/to/AX3120G-RC1.zip`. Verify the output identifies TA034 RC1.

Windows users can replace python3 with py -3. The destination filesystem must support hard links (use the local system disk instead of a FAT32 USB drive). The output ZIP has the same four regional image payloads as the archived RC1; ZIP metadata/compression may differ.

## What the patcher does
The JSON patch describes sparse XOR differences relative to the exact known system.ubi; it contains no complete firmware image. It verifies the original and resulting full-image hashes and preserves the other three image payloads unchanged. The separately published ARM source explains the custom module; this tool does not assemble or relink it. This is a deterministic reproduction of the archived RC1 image contents, not a complete from-source build pipeline.

## USB and compatibility

See the [USB preparation and field report](usb-update-and-reset.md) for the exact directory layout, timing and safety limits.

The studied updater expects an update directory on a FAT32 USB drive containing boot.img, mbl2.img, system.ubi and tee.img. Remove the USB drive after a completed update according to the applicable service instructions. The project does not automate flashing. Hardware revision and recovery compatibility must be independently established before installation: one Italian unit is confirmed, TA033 backup is absent, and an incompatible update may render a device unusable. No alternate recovery procedure is confirmed. Do not flash if uncertain.

## Other regions
Any user with a matching supported original can reconstruct RC1, but device compatibility is not proven by hashes alone. The US/Canada/Mexico/UK variant and any unknown build are rejected; see reverse-engineering.md for measured differences and future porting work. Do not replace regional bootloader or system images with another region's.
