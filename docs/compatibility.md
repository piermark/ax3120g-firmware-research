# Model and regional compatibility

| Model and package | Status | Evidence |
| --- | --- | --- |
| AX3120G (1000) MTK-F, TA034 `For_other_region` | **Stable v1.0.0** | One Italian unit upgraded from TA033. Exact input hashes required. |
| AX3120G (1000), TA034 US / Canada / Mexico / UK | Experimental | Offline reconstruction only. Do not flash. |
| AX3125H | Unsupported | Separate `spupdate.bin` package |
| AX5120G | Unsupported | Separate `ax5120.ufw` package |
| AX5125H | Unsupported | Separate `spupdate.bin` package |
| Other revisions, models or unknown builds | Unsupported | No validated patch |

## Why the model matters

The multi-model archive groups independent packages. The AX3120G patch targets an ARM application inside `system.ubi` and expects the matching `boot.img`, `mbl2.img` and `tee.img`. Do not rename, mix or cross-flash images. The AUX sequence and experimental reset analysis apply only to the studied AX3120G.

The four observed `spupdate.bin` files all start with `HDR_PART` and occupy 4,071,424 bytes each. Their SHA-256 values differ. These prefixes identify the samples for research only.

| Model | Other region | US / Canada / Mexico / UK |
| --- | --- | --- |
| AX3125H | `ecd2b6f510999eb4` | `30161d19a2c0e2a3` |
| AX5125H | `4f73834b7504755f` | `9f3ac6313bd65208` |

The AX5120G archive entry is a 2,030,880-byte `ax5120.ufw`. No patch or device test exists here for any of these three other models. Shared marketing names or update filenames do not establish compatibility.

For a future port, report the exact model, hardware revision, region, displayed firmware version and which preferences revert after a normal power cycle. Omit serial numbers and device addresses. Do not upload firmware to issues.

See [regional research](regional-port-v1.1.md) and [hardware validation](validation.md).
