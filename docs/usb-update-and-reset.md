# Hisense AX3120G (1000) • USB update, settings and reset

**v1.0.0 uses the same four images as RC1.** Existing RC1 users can skip installation. Check [model compatibility](compatibility.md) first.

**Tested on one Italian AX3120G (1000), MTK-F, originally running TA033.** The owner installed the community TA034 RC1 build from the `For_other_region` package. This guide records that experience and the findings from static analysis. Hisense has not certified this modification.

> **Risk of permanent failure.** There is no verified TA033 backup, downgrade procedure or emergency USB recovery. A factory reset cannot be relied on to restore firmware or recover a failed flash. If the hardware revision, regional package or integrity checks are uncertain, stop here.

## 1. Prepare the USB drive

1. Check the model and factory revision on the product label. The US/Canada/Mexico/UK package remains experimental. Other AX models use different files.
2. Follow the [local build instructions](build.md) on your computer. From the repository root run `python3 tools/verify_package.py /path/to/AX3120G-RC1.zip`. For this build the expected result is **TA034 RC1**. A hash match establishes file identity only.
3. Use a reliable FAT32 drive. Back up anything you need before formatting. Create a single folder named `update` at the drive root.
4. Extract the four files from `AX3120G(1000)_upgrade_file/Update_file(For_other_region)/` in the verified RC1 archive. Copy them directly into `update`. Check the paths below and safely eject the drive.

```text
/update/boot.img
/update/mbl2.img
/update/system.ubi
/update/tee.img
```

Do not copy the ZIP, add another directory level, mix regional images or rename files to `spupdate.bin`. The latter belongs to other models in the multi-model archive.

## 2. Start the update on AUX

**Owner-confirmed procedure for TA033 → TA034 RC1.** Have the USB drive and the original Hisense remote ready before powering on.

1. Power on the soundbar and select **AUX**. Insert the prepared USB drive. Check that the display still shows **AUX**.
2. **Within 60 seconds of powering on**, press these five buttons in order on the soundbar remote. Use individual presses.

   **⏮ Previous → ⏮ Previous → ⏭ Next → ⏭ Next → ⏯ Play/Pause**

3. Let the update finish. Maintain stable power. Do not press more buttons, unplug the drive or disconnect power while the unit may be writing.
4. Once completion is clear and the bar has returned to normal operation, remove the drive. Check the displayed firmware version and test audio. A fixed waiting time or a black display alone cannot establish completion.

The 60-second window is part of the successful field procedure. The exact timeout in TA033 has not been established from its code.

### If nothing happens

- Check the source, timing, folder depth, file names and package verification. Only retry once the bar is clearly idle and operating normally.
- The owner succeeded after changing USB drives. The earlier drive was already FAT32. The drive and directory layout were not tested independently.
- Avoid repeating the sequence in standby. If the display stays dark and update activity is uncertain, seek service advice before interrupting power.

## 3. Verify the installed preferences

The tested unit displayed **TA034**. That version string is shared with the stock build. To check the patch, select distinctive values, power off normally, switch back on and inspect each setting again. Repeat with different values to exclude a fixed default.

| Preference | Owner report after normal power off and on |
| --- | --- |
| DTS Virtual:X | Retained |
| Neural:X | Retained |
| DCL (Dialog Control Level) | Retained |
| DRC (Dynamic Range Control) | Retained |

These observations cover one unit. Persistence after unplugging from mains and the audible effect of each setting across codecs still need independent tests. The patch saves the selected values without forcing Virtual:X permanently off.

**Surround level.** TA034 records `sur_en` and `sur_vol` separately and references `mas_set_surround_vol_ipc`. The on/off switch and numeric level are distinct. Their acoustic effect on this 3.1.2 system has not been measured.

## 4. Factory settings reset — inferred from TA034, untested on hardware

> **Potentially destructive.** Expect loss of settings. Photograph your current values first. A reset is optional and was not required for the successful update. Skip it if the bar is working correctly.

The strongest candidate from the code is a **long press of the physical Power button while the soundbar is on**. No reset entry was found in the ordinary settings menu. The steps below describe a candidate procedure for a deliberate settings reset. The exact hold duration and front-panel confirmation remain unverified.

1. With the bar operating normally and no update in progress, remove any USB drive. Turn on the bar, select **OPT** (optical input) and leave the settings menu. Check that OPT remains selected. The normal Bluetooth state fails the reset check.
2. Press and hold **Power on the soundbar itself**. Release at the first reset indication or change of power state. If the unit just switches off, treat the reset as unconfirmed. Avoid repeated attempts or other key combinations.
3. Allow any automatic power transition to finish. Once idle, turn the bar back on if necessary. Check several previously changed preferences. A normal shutdown by itself does not prove a factory reset.

The software reset path invokes multiple audio reset handlers and the RC1 preference cleanup. It does not establish a complete wipe of every pairing or memory partition. Do not expect it to restore TA033. The original infrared remote also has a candidate path on OPT. Hold its Power key instead of the physical button. It requires 50 repeat events versus 25 for the panel. Neither duration has been measured. Do not try both if a reset has already started.

## 5. Hi-Concerto and HDMI ARC

Hi-Concerto combines the television speakers with the soundbar. It requires a **compatible Hisense TV with Hi-Concerto support** and a supported soundbar/firmware combination. On compatible TVs, connect via HDMI ARC/eARC and look under **Settings → Sound → Audio Output → TV Speaker with Soundbar (Hi-Concerto)**. Menu wording varies by model and region.

A Sony BRAVIA connected over ARC does not provide this Hisense option. Use the TV's audio system output for ordinary ARC operation. A missing Hi-Concerto entry on the bar is not evidence of a failed update. Hi-Concerto operation with this RC1 build has not been tested on a compatible Hisense TV.

## 6. Standby behavior and ADB hypothesis

On the owner's TA033 unit, entering the sequence in standby left the display dark and the controls unresponsive. The owner observed normal operation again after power was restored. This observation is **not a recovery procedure**.

TA034 contains a USB Tuning path that switches the USB controller toward device mode and calls an ADB startup routine. A related mode is a plausible explanation for the standby behavior. No TA033 code trace links the sequence to that routine, and no USB enumeration, ADB session or shell was confirmed. Do not connect two powered USB host ports with an improvised cable.

## 7. Technical evidence

Addresses are ARM virtual addresses in the studied TA034 application unless stated otherwise. They are not raw offsets into the USB images.

| Location | Finding |
| --- | --- |
| `upgrade_app` at `0x140E4` | Builds image paths under the mounted drive's `/update/` directory. |
| `0xFFBA8` and `0xBA0A4` | `guiWrapperDspUpgradeStart` and `upgCtrlUsbUpgradeEvent` participate in update handling. |
| `0x54700` and `0x549D4` | Physical and infrared input handlers use separate event types. Power maps to code `0x74`. |
| `0x53D70`, `0x53E34`, `0x541A8` | The hold counter advances every five repeat events. Physical Power requires five groups under mask `0xE020`. Remote Power requires ten groups under mask `0x0020`. Repeat counts cannot be converted to seconds without input timing. |
| `0xF001C` → `0xF0174`, `0x135BA4`, `0xF2254` | Source index 2 displays OPT and maps to state `0x0020`, accepted by both masks. BT is index 5 (`0x0100`), excluded by both. |
| `0x120084` and `0x1202A0` | Physical and IR mapping rows both produce reset event `0x1002`. |
| `0xE783C` → `0xF1B84` | Event dispatch calls `guiWidgetFactoryResetProcess`. |
| `0xFA62C` and `0xFA7EC` | `guiWrapperWidgetFactoryReset` calls audio reset routines and the RC1 cleanup hook. |
| `0xFB52C` → `0xFB578` → `0x10E47C` | `guiWrapperWidgetUsbTuning` calls `guiWrapperUsbAdbStart`. |

### What changed in RC1

The original startup code at `0xF7EF4` initializes Virtual:X to ON. RC1 adds a preferences module and four save hooks. It stores a 13-byte versioned record with CRC32 at `/data/misc/ax3120_dts.v1`. Missing or invalid data falls back to the original defaults. The reset hook calls `0x17F7F8` to clear the saved preferences. A factory settings reset can therefore bring back the original default values even while RC1 remains installed.

In the emulated MAS test, preloaded OFF/ON/OFF choices yielded ON/ON/ON on stock TA034 and OFF/ON/OFF on RC1. This tested the software parameter. The owner's power-cycle report provides separate evidence on hardware.

### RC1 image checksums

The reference archive was verified with the project's verifier. Only `system.ubi` differs from the original TA034 image set. Compare extracted files, since ZIP compression and metadata can vary.

```text
8bed32cde5ac24ca8fa87b1f6ab9bd394d93f1e2b45bf176a5097fc95366c09c  boot.img
94d3373daae93915af7b9f8ea6513e60b64700705718c2d2d2762468c372d39c  mbl2.img
f59077389f4dfe0468745a69a63f8341a9486134b79879e1d334d44979d05665  system.ubi
7fe637915956fec10141a91df4793c39631db7fb3fde70b36288c42c44e01199  tee.img
```

### Other service findings

- The updater references `/run/media/sda1`, `/run/media/sdb1` and `/run/media/mmcblk1p1`. These are internal Linux mount points. Create only the `update` directory on the USB drive.
- The separate recovery service and bootloader references have not yielded a tested recovery method. No read-only TA033 backup onto a normal USB stick has been demonstrated.
- Bluetooth Classic advertised a vendor service on RFCOMM channel 10. A passive connection ended without application data. No Bluetooth shell or firmware export was demonstrated.
- If bass disappears after installation, check the [wireless subwoofer pairing procedure](subwoofer-repairing.md) before considering a reset.

## Further reading

See [ARM implementation](implementation.md), [platform and service research](platform.md), [regional comparison](reverse-engineering.md), [validation history](validation.md).
