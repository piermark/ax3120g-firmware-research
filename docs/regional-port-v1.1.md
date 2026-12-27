# Regional port: TA034 US / Canada / Mexico / UK

> **Hardware testing**
> We installed and tested only the European TA034 RC1 build (`For_other_region`) on one Hisense AX3120G (1000) MTK-F in Italy. We checked the US, Canada, Mexico and UK variant offline only. We have never installed that variant on a soundbar. Do not flash the experimental image.

## What was verified

The two known TA034 appmainprog files are each 1,308,116 bytes. They differ at 756 byte positions. Both use the same ELF program-header layout. The regional system.ubi files differ at 127,570 byte positions; the regional mbl2 images also differ. This is why the EU filesystem delta cannot simply be applied to a US image.

Reconstruction uses the UBIFS appmainprog dentry, inode 0x9b5 and 320 data blocks in the exact known image. The analyzer checks UBI EC/VID CRCs, UBIFS node CRCs, data sizes, decompressed raw DEFLATE blocks, and the full original ELF and system image SHA-256 hashes. Unknown hashes are refused before modifications.

The original Virtual:X assignment moves by four ARM bytes, from EU 0xF7EF4 to US 0xF7EF8. It remains unchanged (MOV R2,#1); our existing module restores the selected setting after the original defaults.

| Hook | EU/other | US/CA/MX/UK | Destination |
|---|---|---|---|
| Restore | 0xF7EFC | 0xF7F00 | 0x17F5D4 |
| Save 1 | 0xF9874 | 0xF9874 | 0x17F6B4 |
| Save 2 | 0xF98B0 | 0xF98B0 | 0x17F6B4 |
| Save 3 | 0xF98EC | 0xF98EC | 0x17F6B4 |
| Save 4 | 0xF9928 | 0xF9928 | 0x17F6B4 |
| Reset | 0xFA7EC | 0xFA7F0 | 0x17F7F8 |

The original replaced instructions and the branch offsets are checked before insertion. The compared PLT region (0x23FFC–0x24940) and menu resume region (0xF9800–0xF9A10) are byte-identical. The same linked 832-byte module, preserved in rc1-module.json, can therefore be relocated into the same virtual address with the corrected startup and reset hooks. It is the archived linked custom module; no assembler or vendor executable is included. Independently applying these ELF changes to the EU original recreates the exact archived RC1 ELF hash, not just an approximate implementation.

The experimental US ELF SHA-256 is:
`7f7153cd197f9c449eb3eaddf5172ff77152520d274d1b97beadc4bfb54dd524`.

## Filesystem method

The US candidate is built from the user's own US system.ubi, not from Europe. The tool groups data blocks 0, 231–235 and 295–319 into three contiguous runs within their original LEBs. It tries raw-DEFLATE compression levels and strategies, then chooses a combination whose aligned node lengths fit the exact original occupied region. If no exact layout exists, it refuses rather than overwriting neighboring nodes. It updates changed data-node CRCs, inode size/CRC, and affected leaf-index offsets/lengths/CRCs. It then scans the resulting image again, tests all traced index pointers and leaf keys, reconstructs the executable and compares all unrelated UBIFS nodes byte-for-byte.

The checked local build changes only the four physical eraseblocks 71, 74, 75 and 445. It has the same 59,244,544-byte geometry as its original. The algorithm does not independently validate every aspect of LPT accounting, journal/orphan state, full kernel mount behavior, or secure boot. It is therefore not a flashing recommendation.

## Offline outcome

| Check | Result |
|---|---|
| UBI EC/VID header CRCs | Pass |
| CRC-valid UBIFS nodes identified | 38,989, unchanged |
| Traced index references resolved | 38,554 |
| Leaf references | 33,732 |
| Reconstructed executable equals intended port | Pass |
| Blocks in edited groups | 31 |
| Changed index nodes | 6 |
| Unrelated UBIFS nodes match | Pass |
| Two runs under the same local zlib | Byte-identical |
| US-only input archive | Pass |
| Unknown ELF rejected | Pass |
| Original files unchanged | Pass |
| Stable other-region wrapper | All 4 RC1 payloads byte-identical |
| US output without explicit experimental flag | Refused |
| Multi-region build without region selection | Refused |
| QEMU / MAS on US candidate | Not performed |
| US physical soundbar | Not tested |
| Recovery and rollback | Not confirmed |

Observed candidate system.ubi SHA-256:
`5ebc5fb9a573581767e4be3874497cd87b3eabe6b99ae8463f7a0591837be805`.

The exact compression layout and candidate image hash may vary with zlib versions. The uncompressed ELF, verified geometry, CRC checks, index checks and preservation of unrelated nodes are the key assertions. A different resulting system hash is a new candidate, not an automatically qualified release.

## Next steps

Run the existing isolated MAS/QEMU test adapted to the US original and candidate, run independent UBIFS validation, then seek hardware testing only after recovery options are established. The current v1.0 physical result applies only to the Italian unit. Do not label other devices or regional packages as supported without evidence.
