# Reverse engineering methodology

This is a record of the offline analysis, not a claim that source code for the original product is available.

1. Identify the exact model and factory version. Separate regional folders and calculate SHA-256 of all image payloads. Never infer firmware compatibility from a model name alone.
2. Inspect FIT image hashes. Scan UBI EC/VID headers and UBIFS node headers, verify CRCs, decode inode/dentry/data keys, reconstruct appmainprog from indexed 4096-byte data blocks (including raw DEFLATE type 2). The original EU ELF is 1,308,116 bytes.
3. Inspect ELF load segments, dynamic symbols and ARM instructions. Resolve references to strings and menu handlers, and follow the startup path to the original MOV R2,#1 at 0xF7EF4. Identify the four preference fields and reset path. Trace calls to USB updater, gadget scripts and bootloader service functions independently.
4. Build a separate preference module with an internal versioned record and integrity check. First test the standalone module, then hook application startup, menu-setting handlers and reset. Compare original and lab ELF byte ranges rather than assuming a one-byte patch.
5. Use QEMU ARM with extracted local libraries and MAS to compare controlled startup sequences. Simulate the IPC readiness notification in the test, not the audio hardware. Verify file access and MAS parameter independently.
6. Rebuild the filesystem image and compare against the original. The archived RC1 differs in only four physical eraseblocks (71, 74, 75, 445, zero-based, 128 KiB), including data/inode/index changes. Do not edit compressed UBIFS nodes in place without accounting for their CRC, size and index pointers.
7. Hardware outcome: one Italian unit updated successfully and the owner confirmed Virtual:X and DCL persistence. No manufacturer signature or recovery was verified.

The project ships an exact sparse XOR reconstruction delta, not a generic UBIFS editor or a from-source firmware build. The separate assembly source documents what was added. The delta is verified by the original and target full-image SHA-256 and has no standalone firmware image.

## Why the other regional image is not supported yet

The companion TA034 package is labelled US, Canada, Mexico and UK. Its system.ubi differs from the European-labelled image by 127,570 bytes. At 9,457 positions changed by RC1, even the original regional bytes differ. Its mbl2 SHA also differs. Applying the EU delta directly would be incorrect.

| Component | For_other_region | US/Canada/Mexico/UK |
|---|---|---|
| system.ubi SHA-256 | 86fb1cab6405ea955fdd94fba66a1b259520205a84f9ef44fdd39fe16b49c675 | fb9f653931eefefa692697e96bc41164801c0d532706840b2ae48d58aeb5fe43 |
| appmainprog SHA-256 | 71e27e8a22808861448b1a2289d9e4dc470f4372740364ce9ca685fcaaee2a07 | 89ce516a2f7ce16a852eb0d82236c09f48ec08fecea753f447254ec514cd7a7b |
| mbl2 SHA-256 | 94d3373daae93915af7b9f8ea6513e60b64700705718c2d2d2762468c372d39c | 0a0eb5e7ad6177e6755f6a3ebefe5671ec763e2bee8a71dd4dda941f4de24700 |

Disassembly comparison shows the four save hook instructions match at the measured addresses, but the startup and reset sites do not: at 0xF7EFC the EU ELF has 58301be5 and the other variant has 1b20c3e5; at 0xFA7EC the EU ELF has 3c304be2 and the other has eb1600eb. A separate, correctly relocated ARM module and UBIFS reconstruction are necessary, followed by emulation and hardware validation. The patcher deliberately refuses unsupported originals. Country names are package labels, not guarantees about an individual device.
