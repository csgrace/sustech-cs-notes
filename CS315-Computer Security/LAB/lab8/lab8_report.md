# Computer Security Lab 8: Nailgun Defense

**Name:** 魏宇晴
**Student ID:** 12311043

## 1. Lab Overview and Experimental Setup

Nailgun exploits the external debug infrastructure of an ARM processor. By halting another
core and injecting instructions through the debug registers, the attack can switch execution to
EL3 and read a secure register that is not normally accessible from the non-secure Linux kernel.
This lab first reproduces the attack on the freshly built (unmodified) kernel and then protects
the memory-mapped debug-register page with an ARM Stage-2 translation table configured from
the hypervisor level (EL2).

The experiment used a Raspberry Pi 3 Model B+ with a USB-to-TTL serial adapter. The serial
connection used GPIO pin 6 (GND), pin 8 (TXD), and pin 10 (RXD), with TXD and RXD crossed.
The adapter VCC pin was not connected; the Pi was powered through its micro-USB port. The
serial console was configured as a USB-serial COM port, 115200 baud, 8 data bits, no parity,
one stop bit, and no flow control, and was accessed with PuTTY.

The SD card was flashed with the Lab 7 image (`nailgun-new-pi.img`). The Lab 8 kernel source
(`linux-5.10.63-rpi.tar.gz`) was extracted and built in an Ubuntu virtual machine using the
`arm-linux-gnueabihf-` cross-compiler. I am currently in the middle of switching computers:
the current PC could not set up WSL and the previous machine's WSL/Ubuntu installations had
been removed, so the kernel was built inside the Ubuntu virtual machine that the TA provided
in Lab 3; the `seed@VM` prompts in the screenshots come from it. The provided reference files
were used from `lab8-extra-file/`.

## 2. Baseline Kernel and Module

Before replacing anything, I booted the existing Lab 7 SD card and checked the running
kernel: it was `5.10.63-v7+`, the stock Lab 7 build from Sep 28 2021 (Figure 1).

<div align="center">
  <img src="screenshots/03_lab7_kernel_check.png" alt="Running Lab 7 kernel (login, uname, dmesg)" style="max-width:100%"><br>
  <b>Figure 1. Running the original Lab 7 kernel before replacement</b>
</div>

On the Ubuntu build machine, I configured the provided kernel source with
`bcm2709_defconfig`, kept the 32-bit ARM configuration, and set `CONFIG_LOCALVERSION` to
`-v7+` so that the built kernel keeps the same release string as the Lab 7 image; the resulting
kernel release was `5.10.63-v7+` (Figure 2).

<div align="center">
  <img src="screenshots/04_baseline_build.png" alt="Kernel release" style="max-width:100%"><br>
  <b>Figure 2. Kernel release and generated image (make -s kernelrelease)</b>
</div>

I then built the kernel image, device trees, and modules:

```text
make -j8 ARCH=arm CROSS_COMPILE=arm-linux-gnueabihf- \
     HOSTCFLAGS=-fcommon KCFLAGS=-march=armv7-a \
     zImage dtbs modules
```

followed by the Nailgun attack module. The module was compiled with `KERNELDIR` pointing to
the same 5.10.63 source tree used for the kernel build (Figure 3).

The generated module was `nailgun.ko` (7068 bytes), and the build also produced
`arch/arm/boot/zImage` (6358256 bytes) and
`arch/arm/boot/dts/bcm2710-rpi-3-b-plus.dtb` (29558 bytes).

<div align="center">
  <img src="screenshots/04_baseline_build2.png" alt="Nailgun module build" style="max-width:100%"><br>
  <b>Figure 3. Nailgun module built against the new kernel (nailgun.ko)</b>
</div>

I then copied the built kernel, device tree, and module onto the SD card and booted the Pi.
The board reported the same release string with the new build timestamp (`#1 SMP Fri Nov 13
12:51:38 EST 2026`), and the module loaded without errors.

## 3. Question 1: Kernel and Module Verification

Two facts have to be proven: (1) the kernel running on the Pi was replaced with the one built
in this lab, and (2) the Nailgun module was built against the new kernel headers.

**(1) Kernel replacement.** The stock Lab 7 image boots kernel `5.10.63-v7+` built on
Sep 28 2021 (Figure 1). After the freshly built kernel was deployed, the Pi reported the same
release string but with the new build timestamp `#1 SMP Fri Nov 13 12:51:38 EST 2026`
(Figure 4). The changed build timestamp, together with the matching `uname -r`, proves that
the running kernel is the one built in this lab rather than the stock image.

**(2) Module built with new headers.** The module was compiled with
`KERNELDIR=/home/seed/lab8/lab8-nailgun-defense/linux`, i.e. the same source tree used for the
kernel build, where `make -s kernelrelease` prints `5.10.63-v7+` (Figure 2); the build produced
`nailgun.ko` (Figure 3). After copying `nailgun.ko` to the boot partition, loading it with
`sudo insmod /boot/lab8/nailgun.ko` succeeded without a "version magic" or "Invalid module
format" error (Figure 4), which would occur if the module had been built against different
headers. The matching kernel release, the successful module load, and the explicit
`KERNELDIR` path together show that the module was built with the intended kernel headers.

## 4. Question 2: Nailgun Attack on the Unprotected Kernel

On the freshly built (unmodified) kernel, I loaded the module and inspected the kernel log
(Figure 4). The attack completed all ten debug-register operations (Step 1–10) and read the
SCR value `0x000001b1`, which matches the reference value given in the lab instruction. This
demonstrates that the unmodified kernel does not prevent the Nailgun access path: the module
can reach the memory-mapped debug infrastructure and escalate to EL3.

<div align="center">
  <img src="screenshots/05_attack_unprotected.png" alt="Successful Nailgun attack" style="max-width:100%"><br>
  <b>Figure 4. Successful Nailgun attack on the unprotected kernel</b>
</div>

## 5. Defense Implementation

For the defense version, I replaced `arch/arm/kernel/head.S` and
`arch/arm/boot/dts/bcm2710-rpi-3-b-plus.dts` with the provided files from
`lab8-extra-file/modified/`. The device tree reserves the physical range

```text
0x32000000 – 0x321fffff
```

with the `no-map` property, so Linux never allocates this 2 MB region and it stays available
for the Stage-2 translation tables. The modified `head.S` builds the Stage-2 tables during
early boot (on both the primary and the secondary CPUs):

- the whole address space is identity-mapped at Stage-2 (IPA = PA);
- the 2 MB block that contains the tables themselves is invalidated (entry
  `STAGE2_SELF = 0x32030C80`);
- the L3 descriptor of the debug-register page `0x40030000 – 0x40030fff` is zeroed,
  so any Stage-2 translation of that page faults.

I rebuilt the kernel, device trees, and modules with the same commands as before (only the
two modified files were recompiled), rebuilt `nailgun.ko`, and replaced the boot files on the
same SD card: `kernel7.img`, `kernel.img`, `bcm2710-rpi-3-b-plus.dtb` (now containing the
`reserved-memory` node), the overlay files, and the rebuilt `nailgun.ko`.

## 6. Question 3: Effectiveness of the Defense

After booting the protected kernel, I checked the kernel release and loaded the same Nailgun
module (Figure 5). After the `insmod` command, the console produced **no further output**: no
Step messages, no SCR value, and the shell prompt never returned. Typing produced no echo, and
the system had to be power-cycled.

Unlike the baseline experiment, the attack could not complete. When the module touched the
debug-register page, the Stage-2 walk hit the invalidated L3 descriptor and raised a Stage-2
translation fault. The kernel does not handle that exception gracefully at EL2; execution ends
in an endless loop, which is exactly the hang that was observed. The same module that printed
Step 1–10 and `SCR=0x1b1` on the unprotected kernel now hangs the system, which is the
evidence that the Stage-2 defense blocks the Nailgun access path.

<div align="center">
  <img src="screenshots/07_attack_blocked.png" alt="Nailgun blocked" style="max-width:100%"><br>
  <b>Figure 5. Nailgun blocked by the Stage-2 defense</b>
</div>

## 7. Question 4: Translation of `0x40030000 + [last three ID digits]`

My student ID is 12311043, so the last three digits are `043`. Following the convention of the
instruction (e.g. ID 12150073 gives IPA `0x40030073`), the digits are appended as a
hexadecimal number:

```text
IPA4 = 0x40030000 + 0x043
     = 0x40030043
```

The defense configures `VTCR = 0x80000040`, i.e. T0SZ=0 (the IPA space covers the whole 32-bit
range) and SL0=1 (the walk starts at Level 1), with a 4 KB granule. `VTTBR` holds the table
base `0x32000000`. The walk of `0x40030043` proceeds as follows.

**Level 1.** The L1 index is `IPA[31:30] = 01` (the IPA lies in the 1 GB region
`0x40000000–0x7fffffff`), so the L1 descriptor is at

```text
L1 descriptor address = 0x32000000 + 1 * 8 = 0x32000008
```

In `head.S`, entry 1 of the L1 table is written as a pointer to the L2 table:

```text
L1 descriptor value = 0x32010003 (low word), 0x00000000 (high word)
```

Bits [1:0] = `11`, i.e. a table descriptor, so the walk continues at the L2 table
`0x32010000`.

**Level 2.** The L2 index is `IPA[29:21]`. Since `0x40030043` lies in the first 2 MB block of
the 1 GB region, the index is `0` and the L2 descriptor is at

```text
L2 descriptor address = 0x32010000 + 0 * 8 = 0x32010000
```

`head.S` replaces entry 0 of this L2 table by a pointer to the L3 table:

```text
L2 descriptor value = 0x32020003 (low word), 0x00000000 (high word)
```

Bits [1:0] = `11`, again a table descriptor, so the walk continues at the L3 table
`0x32020000`.

**Level 3.** The L3 index is `IPA[20:12] = 0x30` (the page `0x40030000` is the 48th 4 KB page
of the 2 MB block), so the L3 descriptor is at

```text
L3 descriptor address = 0x32020000 + 0x30 * 8 = 0x32020180
```

`head.S` explicitly invalidates the debug-register page by zeroing this entry:

```text
L3 descriptor value = 0x00000000 (low word), 0x00000000 (high word)
```

Bits [1:0] = `00`, i.e. an **invalid descriptor**. The input IPA `0x40030043` has page offset
`0x043` and lies inside the invalidated page `0x40030000–0x40030fff`. The walk therefore stops
with a Stage-2 translation fault: no physical address is produced, and any access to the debug
registers (including the one performed by the Nailgun module) traps and hangs the system.

## 8. Question 5: Translation of `0x40000000 + [last seven ID digits]`

My student ID is 12311043, so the last seven digits are `2311043`. Following the same
convention (e.g. ID 12150073 gives IPA `0x42150073`):

```text
IPA5 = 0x40000000 + 0x2311043
     = 0x42311043
```

**Level 1.** `IPA[31:30] = 01`, so the same L1 table descriptor as in Question 4 is used:

```text
L1 descriptor address = 0x32000008
L1 descriptor value   = 0x32010003 (low word), 0x00000000 (high word)   → table
```

**Level 2.** The L2 index is `IPA[29:21]`:

```text
L2 index = 0x42311043[29:21] = 17  (0x011)
L2 descriptor address = 0x32010000 + 17 * 8 = 0x32010088
```

This entry was written by the initialization loop of `head.S` (the loop fills 512 2 MB block
descriptors for `0x40000000–0x7fffffff`; for entry *i* the output address is
`0x40000000 + i * 0x200000`). For index 17:

```text
L2 descriptor value = (0x422 << 20) | 0x4C9 = 0x422004C9  (low word)
                      0x00400000                          (high word)
```

Bits [1:0] = `01`, i.e. a valid **block descriptor** covering the 2 MB block
`0x42200000–0x423fffff`, so the walk finishes here. The output address comes from the
descriptor's bits [31:21] (`0x422`) combined with `IPA[20:0]` (`0x111043`):

```text
PA5 = 0x42200000 + 0x111043
    = 0x42311043
```

The translation succeeds and is identity-mapped: `PA5 = IPA5 = 0x42311043`. Unlike Question 4,
this address is not inside the invalidated debug page, and it is not inside the invalidated
2 MB table region, so no descriptor on the path was modified by the defense and the walk
completes normally.

## 9. Bonus Question

**Status:** Completed.

The last digit of my student ID is `d = 3`, so the additional protected page is

```text
0xA0000000 + 3 * 0x1000 = 0xA0003000
    through
0xA0000000 + 3 * 0x1000 + 0xfff = 0xA0003fff
```

and the requested test IPA is

```text
0xA0000000 + 3 * 0x1000 + 0x120 = 0xA0003120
```

### Table layout

The range `0xA0003000–0xA0003fff` lies inside the 1 GB region
`0x80000000–0xbfffffff`, which the reference `head.S` maps with a single L1 block
descriptor. To protect one 4 KB page inside it, I split the region with two new tables placed
in free space of the reserved 2 MB region (they do not overlap the existing tables, and they
stay inside the 2 MB block that is already invalidated by `STAGE2_SELF`):

- a new L2 table at `0x32040000` with 512 identity-mapped 2 MB block descriptors for
  `0x80000000–0xbfffffff` (same `0x4C9` / `0x00400000` attributes as the original 1 GB block,
  so the rest of the region behaves exactly as before);
- a new L3 table at `0x32050000` with 512 identity-mapped 4 KB page descriptors for
  `0xa0000000–0xa01fffff` (same `0x4CB` / `0x00400000` attributes as the existing L3 table);
- L2 entry `0x100` is replaced by a table descriptor pointing to the new L3 table;
- L3 entry `0x3` is cleared to zero, which invalidates the page `0xa0003000–0xa0003fff`;
- L1 entry 2 is replaced by a table descriptor pointing to the new L2 table.

### Stage-2 walk of the test IPA `0xA0003120`

| Level | Descriptor address | Descriptor value (low, high) | Meaning |
|---|---:|---|---|
| L1 | `0x32000010` | `0x32040003, 0x00000000` | Table descriptor → L2 table at `0x32040000` |
| L2 | `0x32040800` | `0x32050003, 0x00000000` | Table descriptor → L3 table at `0x32050000` |
| L3 | `0x32050018` | `0x00000000, 0x00000000` | Invalid descriptor |

`IPA[31:30] = 10` selects L1 entry 2 at `0x32000000 + 2 * 8 = 0x32000010`, which is now a
table descriptor. `IPA[29:21] = 0x100` selects L2 entry 256 at
`0x32040000 + 0x100 * 8 = 0x32040800`, which points to the new L3 table. `IPA[20:12] = 0x3`
selects L3 entry 3 at `0x32050000 + 0x3 * 8 = 0x32050018`. This entry was explicitly zeroed
by the modified `head.S`, so its bits [1:0] are `00`: an **invalid descriptor**. The walk
therefore terminates with a Stage-2 translation fault and no physical address is produced —
the access fails.

### Verification

After deploying the bonus kernel (build `#3 SMP Fri Nov 13 15:20:07 EST 2026`, shown by
`uname -a`), the Pi booted normally. As a functional check, reading ordinary RAM at
`0x20000000` with `busybox devmem` succeeded and returned `0xE8830005`, while reading the
protected address `0xA0003120` terminated the process with a segmentation fault. The control
read shows that the rest of the address space is still usable, and the fault on `0xA0003120`
confirms that exactly the bonus page `0xA0003000–0xA0003fff` is protected. The complete
modified startup file is submitted separately as `12311043_head.S`.

<div align="center">
  <img src="screenshots/10_bonus_walk.png" alt="Bonus verification" style="max-width:100%"><br>
  <b>Figure 6. Bonus verification</b>
</div>

## 10. Conclusion

The baseline experiment showed that the Nailgun module can access the debug infrastructure on
the unmodified kernel and read the Secure Configuration Register (`SCR=0x1b1`), confirming the
vulnerability. For the defense, the modified kernel reserves a 2 MB region (`0x32000000`–
`0x321fffff`) via the device tree and builds a Stage-2 translation table set in `head.S` during
early boot. The tables identity-map the whole address space except the debug-register page
(`0x40030000–0x40030fff`), whose L3 descriptor is invalidated. When the same module is loaded
after deploying the defense, the access causes a Stage-2 translation fault and the system hangs
instead of printing the SCR value, proving that the hypervisor-level defense stops the attack.
The translation walk examples also illustrate the difference between the invalid protected page
(Question 4, fault, no PA) and a normal identity-mapped block (Question 5, `PA = IPA`).
