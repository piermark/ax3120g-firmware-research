# Validation

## Offline and emulation
- Early standalone preference prototype: 84 combinations, 3 interruption cases, 122 invalid records, 4 out-of-range writes and simulated reset, according to archived report.
- Mac laboratory v3: original and modified ARM binaries reached application code; standalone preferences passed.
- v4: data survived independent processes, but application initialization stalled waiting for MAS.
- v5/v5.1: actual TA034 mas_thread executed under QEMU; IPC readiness notification simulated after checking its local socket. v5.1 corrected a libc version mismatch.
- v6: first boot excluded as initialization. Same data volumes reused. The test injects records A (Virtual:X OFF) and B (ON), with other tested fields fixed. Original MAS output ON/ON/ON; lab MAS output OFF/ON/OFF. The test reported CONFRONTO_MAS_OK. This proves the parameter follows the test record in that emulated path, not real DSP output.
- Archive comparison: original/RC1 boot.img, mbl2.img and tee.img match. system.ubi differs. The original and patched laboratory executable have six hook changes, ELF header changes and an 832-byte extension.

## Physical validation (27 December 2026)
Owner reports USB upgrade from TA033 to RC1 succeeded after changing the USB drive. Display video confirms TA034, and ARC is shown. Owner reports Virtual:X, Neural:X, DCL and DRC retain selected values after a normal power cycle. See the [field procedure and reset analysis](usb-update-and-reset.md). The owner reports audio and HDMI ARC working. [Subwoofer re-pairing](subwoofer-repairing.md) restored bass. This is the hardware basis for the v1.0.0 designation. The video confirms the displayed build identifier but cannot independently establish installed file hashes.

## Remaining tests
- Full AC power removal and repeated cycles (record explicit results).
- Factory reset via OPT and Power, source switching and extended standby.
- Dolby Atmos, DTS:X, Dolby Digital Plus, PCM stereo, Bluetooth, long-term subwoofer reconnection and HDMI-CEC behavior.
- Recovery/rollback, other units, other regional variants.
- Full from-source rebuild remains outstanding; exact image reproduction from the original archive is now provided by the hash-gated delta patcher.

No known-good TA033 backup exists. No original manufacturer signature was independently authenticated. These limitations should remain visible in any release notes.

## Reconstruction integration checks (final publication package)

Executed using the original multi-region ZIP and the archived RC1 ZIP:
- PASS: reconstructed system.ubi equals reference byte-for-byte.
- PASS: tampered delta rejected.
- PASS: overlapping delta ranges rejected.
- PASS: wrong original image rejected.
- PASS: other regional system image rejected.
- PASS: all four reconstructed image payloads equal reference byte-for-byte.
- PASS: existing output protected.
- PASS: input archive unchanged.

Reproduce the checks with `python3 tests/test_reconstruction.py ORIGINAL.zip REFERENCE_RC1.zip` if both private reference archives are available. The test suite is not a substitute for real hardware testing.
