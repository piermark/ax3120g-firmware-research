# AX3120G research – regional integration v1.1

> **Hardware testing**
> We installed and tested only the European TA034 RC1 build (`For_other_region`) on one Hisense AX3120G (1000) MTK-F in Italy. We checked the US, Canada, Mexico and UK variant offline only. We have never installed that variant on a soundbar. Do not flash the experimental image.

This add-on extends the v1.0 source repository. Merge the contents of this ZIP into the root of the existing repository; it adds new files and does not replace the original patcher.

## Regional status

| Firmware label | Status | Output |
|---|---|---|
| TA034 For_other_region | RC1 tested on one Italian unit | Exact archived RC1 ZIP image payloads |
| TA034 For US, Canada, Mexico, and the UK | Experimental port, checks pass offline only | Laboratory ELF / system.ubi, **not for flashing** |
| Any other original | Unsupported | No patch output |

Region labels do not guarantee compatibility for a specific unit. The tool requires the exact original image hashes, never downloads firmware, and does not communicate with hardware. No original or modified firmware images are shipped. The small JSON module contains only the project's linked ARM addition, not a vendor executable.

## Unified command (Python 3.10+)

Identify an independently obtained original archive:
```sh
python3 tools/patch_firmware.py ORIGINAL.zip
```

Other-region RC1 reconstruction (uses the existing v1.0 build_rc1.py and delta):
```sh
python3 tools/patch_firmware.py ORIGINAL.zip --region other --output RC1.zip
python3 tools/verify_package.py RC1.zip
```

Experimental US/CA/MX/UK laboratory reconstruction only:
```sh
python3 tools/patch_firmware.py ORIGINAL.zip --region us --experimental --output US-LAB-DO-NOT-FLASH.ubi
```
This deliberately produces no USB update ZIP. Do not install the experimental image. It is a research candidate awaiting runtime emulation, full filesystem mount/recovery testing and hardware validation. The original regional bootloader is not changed or copied between regions.

The read-only reverse engineering report can also be obtained using:
```sh
python3 tools/regional_research.py ORIGINAL.zip
```

See [regional port methodology](docs/regional-port-v1.1.md) for the new code-level comparison and validation. See [post-update subwoofer note](docs/subwoofer-repairing.md) for the observed hardware issue and recovery.

The original v1.0 files remain the reference for the European RC1; the new wrapper only changes the entry point. This package is not firmware.
