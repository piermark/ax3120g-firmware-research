# Platform and service research

## Tested target
AX3120G (1000), MTK-F, European/Italian unit. Initial TA033, upgraded to TA034. Source package directory: Update_file(For_other_region). MediaTek MT8518, Linux/Yocto, NAND UBI/UBIFS.

## Firmware structure
- boot.img: kernel/FDT image
- mbl2.img: bootloader
- tee.img: trusted environment
- system.ubi: Linux userspace including /usr/bin/appmainprog and /bin/upgrade_app

## USB updater

See the [USB preparation and field report](usb-update-and-reset.md) for the exact directory layout, timing and safety limits.

Static analysis of TA034 identified the four required image names below the mounted USB /update/ directory. The updater also contains mount strings /run/media/sda1, /run/media/sdb1 and /run/media/mmcblk1p1. The owner reported a successful update after changing USB flash drive and folder layout. The two changes were not isolated, so the original failure cause is unknown.

| ARM virtual address | Finding |
|---|---|
| 0x140E4 (upgrade_app) | Constructs update image paths |
| 0x13524 (upgrade_app) | Image writer |
| 0x15D7C (upgrade_app) | Requires exactly one command-line argument after program name |
| 0xFFBA8 (appmainprog) | guiWrapperDspUpgradeStart checks files |
| 0xBA0A4 (appmainprog) | upgCtrlUsbUpgradeEvent |

The TA034 application includes a separate update.zip invocation with an incompatible argument count for the included updater, and a systemd recovery service with no arguments. No working alternate recovery was demonstrated. The kernel/boot chain may enforce additional checks; lack of explicit signature checks in a traced userspace path is not proof of unsigned-image acceptance in general.

## USB diagnostic research
TA034 includes adbd, enableusb.sh and android-gadget-setup. The USB tuning function references a controller role switch. Gadget configurations include ADB (0E8D:201C) and RNDIS/ADB/ACM (0E8D:2010). No ADB shell was demonstrated on the physical TA033 device. Do not connect two USB host power outputs using a makeshift cable.

The AArch64 mbl2 includes Fastboot-related control flow: string offsets 0x3228E (check_fastboot_mode), 0x322B3 (check_uart_enter), 0x33921 (fastboot_init), 0x33971 (oem reboot-recovery). No usable external entry or rollback mechanism was confirmed.

## Bluetooth research
TA033 Classic SDP exposed A2DP/AVRCP plus a vendor UUID 00006666-0000-1000-8000-00805F9B34FB, SPP profile descriptor 1.2, RFCOMM channel 10. A passive connection closed within roughly 90 ms without exchanging application payloads. No diagnostic shell or OTA protocol was established. A BLE advertisement with another model name was observed but its ownership was not established.

The project does not include device MAC addresses, serial numbers, proprietary commands, authentication bypasses or a flashing tool.
