# What was added to TA034?

## Original behavior
The original ARM instruction at virtual address `0x000F7EF4` is `MOV R2,#1` (little-endian bytes `01 20 A0 E3`). It initializes Virtual:X to ON. An early proof of concept changed the immediate to zero; this was **not** the final solution. RC1 retains that instruction and restores a valid user record after the default initialization.

## Added module
The custom [ARMv7 source](../src/prefs.S) implements three functions: `restore_dts`, `store_dts` and `clear_dts`. The original application grows by 832 bytes (0x340). A new executable, read-only ELF PT_LOAD segment starts at file offset 0x13F5D4 / virtual address 0x17F5D4, replacing an existing PT_NOTE header. It does not make the data segment executable. This was measured from the archived original and laboratory ELF files. The patch adds six branch hooks; it does not replace the DSP libraries.

| Purpose | ARM virtual address | Original | Modified branch destination |
|---|---|---|---|
| Restore at startup | 0xF7EFC | LDR R3,[R11,#-88] | BL 0x17F5D4 |
| Save hook 1 | 0xF9874 | B 0xF99D4 | B 0x17F6B4 |
| Save hook 2 | 0xF98B0 | B 0xF99DC | B 0x17F6B4 |
| Save hook 3 | 0xF98EC | B 0xF99E4 | B 0x17F6B4 |
| Save hook 4 | 0xF9928 | B 0xF99EC | B 0x17F6B4 |
| Reset hook | 0xFA7EC | SUB R3,R11,#60 | BL 0x17F7F8 |

These addresses apply only to the studied TA034 For_other_region ELF. The original instructions at the restore and reset sites are reproduced by the module. The save wrapper transfers control back through the configured menu continuation. Its ABI and continuation must not be assumed portable to another ELF.

## Preference file

Path: `/data/misc/ax3120_dts.v1`. The temporary file is `/data/misc/ax3120_dts.tmp`.

| Offset | Size | Value |
|---|---:|---|
| 0 | 4 | ASCII DTSP |
| 4 | 1 | format version 1 |
| 5 | 1 | Virtual:X (0–1) |
| 6 | 1 | Neural:X (0–1) |
| 7 | 1 | DCL (0–6) |
| 8 | 1 | DRC (0–2) |
| 9 | 4 | CRC32 of bytes 0–8, little-endian |

The original configuration structure stores Virtual:X at +27, Neural:X at +56, DCL at +52 and DRC at +48. DCL and DRC are 32-bit fields in memory.

### Control flow
1. At startup, original defaults are initialized.
2. Restore opens and reads the record, checks exact length, magic, version, CRC and ranges. Invalid or absent data leaves the original values untouched.
3. When one of the four settings is changed, save captures the current values, checks their ranges, writes a temporary record, checks length, calls fsync and closes it.
4. Save renames the temporary file over the previous record and attempts to sync the containing directory. Failed operations clean up the temporary record.
5. Reset removes both files and attempts a directory sync.

CRC32 is an accidental-corruption check, not authentication. Atomic rename reduces interrupted-write risk, but no universal power-loss guarantee is claimed. The ARM code preserves registers and stack alignment at the hooks; it calls existing libc functions and uses an ARM Linux rename syscall.

## Scope of modifications
The original and patched appmainprog SHA-256 hashes are:
- original: `71e27e8a22808861448b1a2289d9e4dc470f4372740364ce9ca685fcaaee2a07`
- lab/RC1 application: `a2bb68a19d6e4fff814967baa8e8e16959ce9d9d4c25a2fce5a2a16d30ef0ac4`

The ELF comparison shows exactly six altered instruction locations, header changes and the added segment. The system.ubi container differs; boot.img, mbl2.img and tee.img are identical by SHA-256. This is not a claim that acoustic behavior across every format has been validated.
