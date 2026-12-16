**Name:** Yuqing WEI  
**UID:** 12311043  
**Final source file:** [`12311043_nailgun.c`](./12311043_nailgun.c)

## 0. Lab Environment and Safety

The provided `nailgun-new-pi.img` is a Raspberry Pi SD/TF-card image, not a
VMware virtual-machine disk. The image was written to the Raspberry Pi card
with Raspberry Pi Imager and verified before booting.

The Raspberry Pi was connected to the USB-TTL converter as follows:

- Physical pin 6 (GND) to converter GND
- Physical pin 8 (TXD) to converter RXD
- Physical pin 10 (RXD) to converter TXD
- No 5 V/VCC connection from the converter

PuTTY was configured as a serial connection using 115200 baud, 8 data bits,
no parity, 1 stop bit, and no flow control. The Raspberry Pi ran a 32-bit
ARMv7 kernel (`5.10.63-v7+`), with matching kernel headers available under
`/lib/modules/5.10.63-v7+/build`.

### Environment evidence

![Raspberry Pi login](./screenshots/S0-4-raspberry-pi-login.png)

![Raspberry Pi system check](./screenshots/S0-7-pi-system-check.png)

![Raspberry Pi system check, continued](./screenshots/S0-7-pi-system-check2.png)

## 1. Restore and Boot the Raspberry Pi

The custom Raspberry Pi image was selected in Raspberry Pi Imager, written to
the TF/SD card, and verified. The card was safely ejected before connecting it
to the powered-off Raspberry Pi. The Raspberry Pi was then powered from its
normal power supply and accessed through the USB-TTL serial console.

The card was never inserted or removed while the Raspberry Pi was powered on.

## 2. Task 1 — Create and Install a Kernel Module

I created the following kernel module. The initialization function runs when
the module is inserted, and the exit function runs when it is removed.

**Listing 1: `simple_module.c`**

```c
#include <linux/module.h>
#include <linux/kernel.h>
#include <linux/init.h>

static int __init simple_module_init(void)
{
    printk(KERN_INFO "Hello world.\n");
    return 0;
}

static void __exit simple_module_exit(void)
{
    printk(KERN_INFO "Exit.\n");
}

module_init(simple_module_init);
module_exit(simple_module_exit);
MODULE_LICENSE("GPL");
```

The module was compiled with the following Makefile. The recipe lines begin
with a real TAB character.

**Listing 2: `Makefile`**

```make
obj-m += simple_module.o

all:
	make -C /lib/modules/$(shell uname -r)/build M=$(PWD) modules

clean:
	make -C /lib/modules/$(shell uname -r)/build M=$(PWD) clean
```

The module compiled successfully, loaded successfully, printed the expected
initialization message, and was removed successfully. The screenshots are the
primary terminal evidence; the short observation below records the result
without duplicating the full terminal output.

![Task 1: module loaded](./screenshots/S1-2-insmod-hello.png)

![Task 1: module removed](./screenshots/S1-3-rmmod-exit.png)


### Question 1 — Exception level and security state

An ordinary Linux kernel module executes in the privileged operating-system
context. On this Raspberry Pi ARMv7 system, the kernel runs at PL1/SVC
privilege in the Non-secure world. It is not executing at the secure monitor
level (Monitor mode) and does not have direct permission to access secure-only
system registers such as SCR.

## 3. Task 2 — Directly Access the SCR

### Task 2.a — SCR instruction

The ARM instruction used to read SCR is:

```asm
mrc p15, 0, Rt, c1, c1, 0
```

Its ARM inline-assembly form is:

```c
asm volatile("mrc p15, 0, %0, c1, c1, 0" : "=r"(value));
```

The lab's test module attempted to execute this access from the normal Linux
kernel context.

The relevant part of `task2/simple_module.c` was:

```c
static int __init simple_module_init(void)
{
    u32 value;

    asm volatile("mrc p15, 0, %0, c1, c1, 0"
                 : "=r"(value));
    printk(KERN_INFO "SCR %08x.\n", value);
    return 0;
}

static void __exit simple_module_exit(void)
{
    printk(KERN_INFO "Exit.\n");
}

module_init(simple_module_init);
module_exit(simple_module_exit);
```

This code was used only for the direct-access test. The final nailgun module
uses the debug instruction-transfer mechanism instead of executing this
instruction directly in the Linux kernel.

### Task 2.b — Invalid access

SCR is a secure monitor/system-control register. A normal Non-secure Linux
kernel cannot directly read it. Consequently, loading the test module caused
an undefined-instruction/invalid-access exception instead of returning a
usable SCR value. The observed `insmod` status was 139, consistent with the
kernel fault being reported in `dmesg`. The available screenshot records the
kernel's `Oops - undefined instruction`, the program counter in
`simple_module_init`, and the exception stack. This is the kernel-level
failure evidence for the test; a separate user-space `Segmentation fault`
line is not required to establish the ARM exception.

![Task 2: invalid SCR access](./screenshots/S2-2-scr-invalid-access.png)

## 4. Task 3 — Read the Debug Authentication Signal

### Task 3.a — DBGAUTHSTATUS instruction

The instruction used to read DBGAUTHSTATUS is:

```asm
mrc p14, 0, Rt, c7, c14, 6
```

The result was transferred to the debug communication register and printed
through the kernel log.

The relevant part of `task3/simple_module.c` was:

```c
static int __init simple_module_init(void)
{
    u32 value;

    asm volatile("mrc p14, 0, %0, c7, c14, 6"
                 : "=r"(value));
    printk(KERN_INFO "DBGAUTHSTATUS %08x.\n", value);
    return 0;
}

static void __exit simple_module_exit(void)
{
    printk(KERN_INFO "Exit.\n");
}

module_init(simple_module_init);
module_exit(simple_module_exit);
```

### Task 3.b — Result and interpretation

The observed value was:

```text
DBGAUTHSTATUS = 0x000000ff
```

The low eight bits contain four two-bit authentication fields. In the ARM
debug-authentication register, the fields describe Non-secure invasive debug,
Non-secure non-invasive debug, Secure invasive debug, and Secure non-invasive
debug access. Each field in `0xFF` is `0b11`, so all four access classes are
enabled. Therefore, the debug authentication state permits the operations
required by this lab.

![Task 3: DBGAUTHSTATUS result](./screenshots/S3-2-dbgauthstatus.png)

The instruction encoding and field interpretation were checked against the
ARM debug-register documentation used during the experiment. The screenshot
above records the observed register value; the register-field explanation is
provided in this report.

## 5. Task 4 — Enable the Halting Debug

The nailgun module maps the Core 0 debug and cross-trigger register blocks:

```c
#define DEBUG_REGISTER_ADDR 0x40030000
#define CTI_REGISTER_ADDR   0x40038000
```

The debug and OS lock registers are unlocked using:

```c
#define EDLAR_OFFSET        0xFB0
#define OSLAR_OFFSET        0x300
#define EDLAR_UNLOCK_VALUE  0xC5ACCE55
#define OSLAR_UNLOCK_VALUE  0x00000000
```

The module then sets the EDSCR HDE bit, configures the CTI gate/output, and
sends the halt pulse to the target processor.

![Task 4: register unlock code](./screenshots/S4-2-step1-unlock.png)

The kernel log confirmed:

```text
Step 1: Unlock debug and cross trigger registers
Step 1 completed
```

## 6. Task 5 — Switch to EL3 and Read the SCR

After Core 0 was halted through CTI, the module saved the target context and
used the debug ITR to execute instructions on the halted target.

### SCR instruction and machine-code conversion

The SCR read instruction is:

```asm
mrc p15, 0, R1, c1, c1, 0
```

The ARM instruction word is `0xEE111F11`. Because the debug ITR register is
written in the byte-reversed representation used by this module, the value
written to EDITR is:

```text
0x1F11EE11
```

The value in R1 is transferred to the debug communication register with:

```asm
mcr p14, 0, R1, c0, c5, 0
```

The corresponding EDITR value is:

```text
0x1E15EE00
```

The module then reads `DBGDTRTX` through the memory-mapped debug-register
interface:

```c
scr = ioread32(param->debug_register + DBGDTRTX_OFFSET);
```

Thus, the target's R1 value is first moved to the target debug communication
register, appears in the local debug block's `DBGDTRTX` register, and is then
copied into the local variable `scr`.

### Execution result

![Task 5 and Task 6 final execution](./screenshots/S5-6-final-scr.png)

The final SCR value was:

```text
0x000001b1
```

The value is the SCR configuration observed after entering the secure monitor
context. Its individual bit meanings should be interpreted using the SCR
register description in the ARM Architecture Reference Manual; the important
experimental result is that the secure register became readable only after
the debug-assisted transition to EL3.

## 7. Task 6 — Restore Context and Exit

Before changing the target context, the module saved the original R0 and DLR.
The DLR was read through the debug instruction transfer path. After reading
SCR, the module:

1. Wrote the saved DLR value through `DBGDTRRX`.
2. Executed the instruction that restored DLR from R0.
3. Wrote the saved R0 value through `DBGDTRRX`.
4. Executed the instruction that restored R0.
5. Sent the CTI restart pulse.
6. Waited until EDSCR reported the non-debug state.

The final log showed that the target processor restarted and that the module
returned successfully:

```text
All done! The value of SCR is 0x000001b1
```

The module was then removed with:

```bash
sudo rmmod nailgun
```

and the command returned status 0.

## 8. Submission Questions

### 8.1 CTI address

The CTI base address used by the lab is:

```text
CTI base address       = 0x40038000
CTICONTROL offset      = 0x000
Global CTICONTROL addr = 0x40038000 + 0x000
                       = 0x40038000
```

The offset comes from the CTI register map, where CTICONTROL is the first
register in the CTI block. The base address comes from the Raspberry Pi 3
Core 0 debug/CTI memory map provided by the lab materials. The module maps the
block with `ioremap()` and adds the register offset to the returned I/O
address.

### 8.2 Another way to unlock the OS Lock

Yes. An external debugger connected through a supported JTAG/SWD/debug
interface could access the CoreSight debug component and issue the appropriate
OS Lock unlock operation. In that setup, the debugger performs the register
access through the physical debug port rather than through a kernel module.

This lab uses memory mapping because the Raspberry Pi is accessed through its
own processor and the experiment is intended to demonstrate how debug
registers and CTI can be controlled from software. Memory mapping also makes
the register offsets, access permissions, halting sequence, and context
restoration visible in the submitted source code. An external debugger would
require additional hardware, wiring, and debugger configuration.
