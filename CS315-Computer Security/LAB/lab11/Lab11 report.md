**Yuqing WEI**

**Student ID: 12311043**

---

## Abstract

This report presents the construction and validation of the Arm CCA (Confidential Compute Architecture) secure boot stack on the Arm Fixed Virtual Platform (FVP), followed by the launch of a Realm VM and the inspection of its CCA attestation token. Task 1 cross-compiles TF-RMM, the CCA-enabled Linux kernel, and TF-A with RME support, boots Linux on the FVP, and then examines the Granule Protection Table (GPT) initialization dispatched in the BL2 stage of TF-A and the Realm Management Interface (RMI) calls dispatched from the Linux KVM hypervisor to the RMM. Task 2 builds kvmtool, copies it into the FVP root filesystem, launches a Realm VM, retrieves a CBOR-encoded CCA attestation token through the Linux TSM interface, decodes its claims with the `evcli` tool, and finally runs a statically linked AArch64 application inside the Realm.

---

## 1 Objectives and Environment

This lab constructs and validates the Arm CCA software stack on the Arm Fixed Virtual Platform (FVP), examines the GPT and RMI mechanisms from boot logs and source code, and then launches a Realm VM to retrieve and inspect a CCA attestation token.

All experiments were performed in the course-provided `aemfvp-builder:latest` Docker container (Ubuntu 22.04, Arm GNU cross-toolchains, FVP_Base_RevC-2xAEMvA model) running under Docker Desktop with the WSL 2 backend on Windows 11. The lab workspace (`linux-cca`, `tf-rmm`, `trusted-firmware-a`, `kvmtool-cca`, `rootfs.ext4`) lives in the WSL 2 Ubuntu 22.04.5 filesystem and is bind-mounted into the container at `/workspace`.

The following components were cross-compiled from the course source bundle:

| Component | Toolchain | Output |
|---|---|---|
| TF-RMM (Realm Management Monitor) | `aarch64-none-elf-` | `tf-rmm/build/rmm.img` |
| Linux kernel (CCA/KVM host) | `aarch64-linux-gnu-` | `linux-cca/arch/arm64/boot/Image` |
| TF-A (Monitor, EL3) | `aarch64-none-elf-` | `build/fvp/debug/bl1.bin`, `fip.bin` |
| kvmtool | `aarch64-linux-gnu-` | `kvmtool-cca/lkvm-static` |

![Figure 1: Task 1 - the four compiled boot-stack artifacts](screenshots/task1_build_outputs.png)

## 2 Task 1: Construct and Validate the CCA Secure Boot Stack

### 2.1 Building TF-RMM, the Linux kernel and TF-A

**TF-RMM** was configured for the FVP platform definition and built with the Arm bare-metal toolchain:

```bash
export CROSS_COMPILE=aarch64-none-elf-
cmake -DRMM_CONFIG=fvp_defcfg -S . -B build -DLOG_LEVEL=40
cmake --build build -j16
```

This produces `build/rmm.img`, the RMM binary that will be loaded by TF-A into the Realm world.

**The Linux kernel** (`linux-cca`, with CCA/RME and KVM support) was built with the AArch64 GNU toolchain:

```bash
export CROSS_COMPILE=aarch64-linux-gnu-
export ARCH=arm64
make defconfig
make all -j16
```

The resulting host kernel image is `arch/arm64/boot/Image` (38.6 MB).

**TF-A** was built in debug mode for the FVP platform with RME enabled. The build embeds the previously built RMM image into the FIP and preloads the Linux kernel as BL33:

```bash
make CROSS_COMPILE=aarch64-none-elf- \
   PLAT=fvp \
   CTX_INCLUDE_AARCH32_REGS=0 \
   ENABLE_RME=1 \
   RMM=../tf-rmm/build/rmm.img \
   FVP_HW_CONFIG_DTS=fdts/fvp-base-gicv3-psci-1t.dts \
   DEBUG=1 \
   ARM_LINUX_KERNEL_AS_BL33=1 \
   PRELOADED_BL33_BASE=0x84000000 \
   all fip
```

The build log shows the RME-specific sources being compiled (`lib/gpt_rme/gpt_rme.c`, `bl2/aarch64/bl2_rme_entrypoint.S`), and produces `build/fvp/debug/bl1.bin` and `build/fvp/debug/fip.bin`. Figure 1 shows all four artifacts.

### 2.2 Task 1.a: Booting Linux on the FVP

The FVP model (`FVP_Base_RevC-2xAEMvA`, provided in the Docker image) was launched with the parameters from the lab instruction: 8 AEMvA cores in two clusters with RME support (`cluster0.rme_support_level=2`), 2 GB of DRAM, secure memory enabled, the BL1 binary in the secure flash, the FIP in flash bank 0, the kernel image loaded at `0x84000000` (`--data "cluster0.cpu0=...@0x84000000"`), and `rootfs.ext4` attached as the virtio block device. The four PL011 UARTs are exposed as telnet servers on ports 5000-5003, and UART0 is also mirrored to `uart0.log`.

Connecting to UART0 with `telnet 127.0.0.1 5000` shows the complete boot: BL1 and BL2 from TF-A print the GPT configuration and enable Granule Protection Checks, BL31 initializes the RMM, and finally the Linux kernel boots. The kernel detects the RMM at boot (`kvm [1]: Using prototype RMM support (version 56.0)`), initializes KVM in VHE mode, mounts the ext4 root filesystem, and reaches the `/` shell prompt, as shown in Figure 2.

![Figure 2: Task 1.a - Linux kernel successfully booted on the FVP](screenshots/task1_boot_login.png)

### 2.3 Task 1.b: Exception level and security state of RMM

The RMM executes at **EL2 in the Realm world** (Realm security state, R_EL2). This is stated in the TF-RMM documentation: *"Realm Management Monitor (RMM) is introduced, executing at R_EL2"* (`tf-rmm/docs/design/...`). In the Arm CCA architecture, the four worlds are the Normal world (Non-secure state, EL2/EL1/EL0), the Secure world (EL3/EL1/EL0), the Root world (EL3, occupied by the Monitor, here TF-A), and the Realm world (EL2/EL1/EL0, occupied by the RMM and the Realm VMs). EL2 in the Realm world is therefore distinct from both the EL2 of the Normal-world hypervisor (KVM) and the EL3 Root-world Monitor. In the boot log, the RMM is initialized by BL31 ("BL31: Initializing RMM", "RMM init start/end") before Linux starts, and the kernel later reports `Using prototype RMM support` when it negotiates the RMI interface.

### 2.4 Task 1.c: Boot process, GPT information, and GPT initialization dispatch in BL2

**Boot process.** The boot chain observed on UART0 is: (1) BL1 boots from the secure flash; (2) BL2 initializes the Granule Protection Table (GPT) and enables Granule Protection Checks (GPC), then loads the remaining images; (3) BL31 starts and initializes the RMM ("RMM init start/end", "RMM setup done"); (4) BL33 (the Linux kernel, preloaded at `0x84000000` and passed as `ARM_LINUX_KERNEL_AS_BL33`) executes at EL2 with VHE, brings up 8 CPUs (`SMP: Total of 8 processors activated`), detects RMM support (`kvm [1]: Using prototype RMM support (version 56.0)`), mounts `rootfs.ext4` read-only, and runs `/sbin/init`, dropping to a shell.

**GPT information in the boot log.** Figure 3 shows the GPT-related lines extracted from `uart0.log`. BL2 prints the GPT boot configuration: `L0GPTSZ/S: 0x0/30` (L0 table size in granules / bits covered by each L0 entry) followed by five PAS (Physical Address Space) regions:

| PAS | Base | Size | GPI | Security state |
|---|---|---|---|---|
| PAS[0] | 0x80000000 | 0x7c000000 (1.94 GB) | 0x9 | Non-secure (0b1001) |
| PAS[1] | 0xfc000000 | 0x1c00000 | 0x8 | Secure (0b1000) |
| PAS[2] | 0xfdc00000 | 0x2000000 | 0xb | Realm (0b1011) |
| PAS[3] | 0xffc00000 | 0x300000 | 0xa | Root (0b1010) |
| PAS[4] | 0xfff00000 | 0x100000 | 0xa | Root (0b1010) |

These GPI encodings match the Granule Protection Information values from the instruction: the bulk of DRAM is assigned to the Non-secure world, with a 28 MB Secure region, a 32 MB Realm region, and two small Root regions at the top of the address space (the Root regions host the GPT itself and EL3 monitor code). After carving out these regions, BL2 prints "Enabling Granule Protection Checks", after which the MMU enforces the GPT on every translation.

![Figure 3: Task 1.c - GPT configuration and RMM initialization in uart0.log](screenshots/task1_boot_gpt.png)

**GPT initialization dispatch in BL2.** The three GPT initialization functions are dispatched in sequence in `arm_bl2_plat_gpt_setup()` in `plat/arm/common/arm_bl2_setup.c` (lines 135-170), which is called from `arm_bl2_platform_setup()` (line 222), itself invoked from the BL2 entry code via `bl2_platform_setup()`. The execution order is:

1. `gpt_init_l0_tables(GPCCR_PPS_4GB, ARM_L0_GPT_ADDR_BASE, ARM_L0_GPT_SIZE)` (line 150) — builds the level-0 GPT: it initializes the entire protected space to `GPT_GPI_ANY` (0xF, all accesses permitted), producing one L0 table whose entries point to L1 tables. The L0 tables are allocated from `ARM_L0_GPT_ADDR_BASE` with size `ARM_L0_GPT_SIZE`.
2. `gpt_init_pas_l1_tables(GPCCR_PGS_4K, ARM_L1_GPT_ADDR_BASE, ARM_L1_GPT_SIZE, pas_regions, ...)` (line 157) — "carves out" the defined PAS ranges (declared as the `pas_regions` array: `ARM_PAS_KERNEL`, `ARM_PAS_SECURE`, `ARM_PAS_REALM`, `ARM_PAS_EL3_DRAM`, `ARM_PAS_GPTS`). It writes the level-1 granule descriptors, filling in the per-granule GPI values (0x8/0x9/0xa/0xb) for the physical address ranges of each world. Each 8-byte L1 descriptor holds the 4-bit GPIs of 16 granules.
3. `gpt_enable()` (line 168) — programs `GPCCR_EL3` so that Granule Protection Checks become active for all subsequent memory accesses.

The order matters: the tables must exist (step 1) before they can be populated (step 2), and the checks must only be enabled (step 3) after every region has its final GPI — enabling GPC too early would block BL2 itself from accessing memory outside the Root space.

### 2.5 Task 1.d: RMI dispatch sites in linux-cca

The host-side KVM code in `arch/arm64/kvm/rme.c` dispatches RMI commands to the RMM; each call site uses an inline wrapper from `arch/arm64/include/asm/rmi_cmds.h`, which issues the corresponding `SMC_RMI_*` call with `arm_smccc_1_1_invoke()`. Two representative dispatch sites are:

1. **`rmi_realm_create()` in `kvm_rme_vm_init` (`rme.c:246`)** — when the host creates a new Realm VM, KVM allocates the Realm Descriptor (RD) page and delegates it together with the stage-2 root page-table granules to the RMM (`rmi_granule_delegate`), then fills a Realm Params structure (RTT start level, base address, VMID) and calls `rmi_realm_create(rd_phys, params_phys)`. This RMI (RMI_REALM_CREATE) registers the new Realm with the RMM: the RD granule transitions from Delegated to RD state, and from this point the memory used by the Realm is owned and protected by the RMM, so the host can schedule the Realm but can no longer read its memory directly.
2. **`rmi_rec_enter()` in `kvm_rec_enter` (`rme.c:1271`)** — on every vCPU run of an active Realm, KVM calls `rmi_rec_enter(virt_to_phys(rec->rec_page), virt_to_phys(rec->run))`. This RMI (RMI_REC_ENTER) is the actual world switch: it hands the CPU to the RMM, which restores the Realm Execution Context (REC) state and enters the Realm world to execute guest code at R_EL1/R_EL0, returning to the host only on an exit (interrupt, fault, or explicit RMI exit).

Two further examples are `rmi_data_create()` (`rme.c:472`, during memory population: the RMM maps a host-delegated data granule into the Realm's IPA space, encrypting/protecting its contents from the host) and `rmi_rec_create()` (`rme.c:1375`, which creates a REC — the Realm execution context holding the vCPU state — from the RD and REC params).

## 3 Task 2: Launch a Realm VM

### 3.1 Task 2.a: Building kvmtool and installing it into the FVP disk

kvmtool was cross-compiled with the AArch64 GNU toolchain:

```bash
export CROSS_COMPILE=aarch64-linux-gnu-
make CROSS_COMPILE=$CROSS_COMPILE ARCH=arm64 clean
make lkvm-static CROSS_COMPILE=$CROSS_COMPILE ARCH=arm64 -j16
```

The build produces a statically linked `lkvm-static` binary (3.2 MB). The `rootfs.ext4` image was then loop-mounted on the WSL 2 host, and the binary was copied into the `/test` directory of the FVP disk (which already contained the Realm guest kernel `Image.tsm` and the guest disk `test_vm.img`), after shutting down the FVP:

```bash
mount -o loop ~/lab11-cca/rootfs.ext4 /mnt/rootfs
cp ~/lab11-cca/kvmtool-cca/lkvm-static /mnt/rootfs/test/
```

![Figure 4: Task 2.a - kvmtool compilation (LINK lkvm-static)](screenshots/task2_kvmtool_build.png)

![Figure 5: Task 2.a - lkvm-static copied into /test of the FVP disk](screenshots/task2_kvmtool_copy.png)

### 3.2 Task 2.b: Booting the Realm VM

The FVP was relaunched with the updated root filesystem. Inside the FVP Linux shell, the rootfs was remounted read-write (`/init.sh`) and the Realm VM was started with kvmtool:

```bash
./lkvm-static run --realm \
   --measurement-algo="sha256" \
   --disable-sve \
   --disk test_vm.img --kernel Image.tsm \
   -m 256 -c 4
```

The guest kernel logs confirm that the VM is running inside the Realm world:

- `RME: RSI version 12.0 advertised` — the guest negotiated the Realm Service Interface (RSI) with the RMM, which is only possible inside a Realm;
- the guest kernel is `6.2.0-rc1-cs315-tsm+`, built with TSM report support;
- `CPU: All CPU(s) started at EL1` and `kvm [1]: HYP mode not available` — the guest sees no EL2 of its own, as expected for a Realm VM;
- the guest mounted its own root filesystem and reached a shell prompt.

![Figure 6: Task 2.b - kvmtool launching the Realm VM with --realm](screenshots/task2_realm_launch1.png)

![Figure 7: Task 2.b - Realm guest kernel booted to its shell (RSI version 12.0)](screenshots/task2_realm_launch2.png)

### 3.3 Task 2.c: Retrieving and inspecting the CCA attestation token

Inside the Realm guest, the attestation report was requested through the Linux TSM configfs interface:

```bash
cd /sys/kernel/config/tsm/report
mkdir report0
cd report0
cat provider            # arm-cca-guest
dd if=/dev/urandom bs=64 count=1 > inblob
base64 outblob
```

`cat provider` reports `arm-cca-guest`, confirming that the report is produced by the Arm CCA attestation path: writing the 64-byte challenge to `inblob` triggers report generation, and reading `outblob` yields the CBOR-encoded CCA attestation token. The Base64 output was saved to `/realm-token.b64` (1605 bytes); after shutting down the Realm and the FVP, `test_vm.img` and the token were extracted from `rootfs.ext4` by loop-mounting on the host.

![Figure 8: Task 2.c - TSM report generation in the Realm guest (provider arm-cca-guest)](screenshots/task2_tsm_token.png)

The `evcli` tool (v2.2.0, built with Go 1.25) was then used to decode the CBOR token:

```bash
base64 -d realm-token.b64 > realm-token.cbor
./evcli/evcli cca print --token realm-token.cbor
```

The token is a CCA attestation token containing a **platform token** and a **realm delegated token**:

| Claim | Value (in our token) |
|---|---|
| cca-platform-profile | `http://arm.com/CCA-SSD/1.0.0` |
| cca-platform-implementation-id | 64-byte prototype ID (starts with the ELF magic `7f 45 4c 46`) |
| cca-platform-instance-id / config | 33-byte placeholder values of the course prototype |
| cca-platform-lifecycle | 12291 (secured) |
| cca-platform-sw-components | four components (BL 3.4.2, M1 1.2, M2 1.2.3, M3 1), each with a sha-256 `measurement-value` and signer-id |
| cca-platform-hash-algo-id | sha-256 |
| cca-realm-challenge | hash of the 64-byte challenge written to `inblob` |
| cca-realm-personalization-value | 64 zero bytes (no personalization) |
| cca-realm-initial-measurement | sha-256 of the Realm's initial state (RIM) |
| cca-realm-extensible-measurements | 4 empty (zero) measurement slots |
| cca-realm-public-key | the Realm's attestation public key |

As the instruction notes, the course prototype uses a **64-byte Implementation ID** (the standard is 32 bytes); its placeholder value (`f0VMRgI...` = ELF magic) is consistent with the course's prototype RMM. The platform claims (profile, lifecycle, hash algorithm, the four software-component measurements) vouch for the CCA platform and are reported by the RMM, while the realm claims (initial measurement, personalization value, public key) describe the Realm VM's own initial state — together they let a verifier check both where the Realm runs and how it was started.

![Figure 9: Task 2.c - evcli decoding the generated CCA attestation token](screenshots/task2_evcli_claims.png)

For comparison, the standard CCA attestation token from the instruction (`cca_example_token.cbor` from the tf-m-tools repository) was downloaded and decoded with the same `evcli` command. Its overall structure is identical to our generated token — platform token plus realm delegated token, lifecycle 12291, and the same 64-byte ELF-magic `implementation-id` placeholder, confirming that the course prototype deliberately uses this 64-byte format. The only notable differences are the platform profile string (`tag:arm.com,2023:cca_platform#1.0.0` in the newer example versus `http://arm.com/CCA-SSD/1.0.0` in our token) and the software-component list: the example carries eight components with distinct measurement types (`RSE_BL1_2`, `RSE_BL2`, `RSE_S`, `AP_BL1`, `AP_BL2`, `SCP_BL1`, `SCP_BL2`, ...) while our prototype platform reports four (`BL`, `M1`, `M2`, `M3`), reflecting the different platform firmware of the two environments.

### 3.4 Task 2.d: A statically linked AArch64 application in the Realm

A minimal C program printing the student ID and name was written and cross-compiled as a fully static AArch64 executable:

```c
#include <stdio.h>

int main(void)
{
	printf("Student ID: 12311043\nName: Yuqing WEI\n");
	return 0;
}
```

```bash
aarch64-linux-gnu-gcc -static hello.c -o hello
# hello: ELF 64-bit LSB executable, ARM aarch64, statically linked
```

Following the instruction, the Realm and the FVP were shut down, `/test/test_vm.img` was extracted from `rootfs.ext4`, the `hello` binary was copied into the guest image (loop-mounted), and the updated `test_vm.img` was returned to the FVP host disk. After rebooting the FVP and the Realm VM, the application executed inside the Realm:

```
/ # /hello
Student ID: 12311043
Name: Yuqing WEI
```

![Figure 10: Task 2.d - the static application running inside the Realm VM](screenshots/task2_hello_realm.png)

### 3.5 Task 2.e: Exception level and security state of kvmtool

kvmtool is a user-space program running on the host Linux (the Normal world) — it executes at **EL0 in the Normal world (Non-secure state)**. It never enters the Realm world itself: it manages the Realm VM purely through the KVM interface (ioctls on `/dev/kvm`), and it is the host kernel at **EL2 of the Normal world** that dispatches the actual RMI calls to the RMM (Section 2.5) and performs the world switch into the Realm. kvmtool therefore only ever sees the Realm through KVM's API; it has no direct access to Realm memory or CPU state, which is exactly the isolation property that CCA enforces against the host.

## 4 Results and Discussion

Both tasks were completed successfully. The boot chain built from source — TF-RMM, the CCA-enabled Linux kernel, and TF-A with RME — booted on the FVP exactly as designed: BL2 initialized the two-level GPT (L0 table plus five PAS regions with GPI values 0x9/0x8/0xb/0xa for the Non-secure, Secure, Realm and Root worlds) and enabled Granule Protection Checks before BL31 started the RMM; the observed log lines match the dispatch order found in `arm_bl2_setup.c` (`gpt_init_l0_tables` → `gpt_init_pas_l1_tables` → `gpt_enable`).

The Realm VM booted with RSI version 12.0 and produced a well-formed CCA attestation token whose two parts reflect the two trust anchors of CCA: the platform claims vouch for the CCA platform, while the realm claims (initial measurement, personalization value, public key) vouch for the Realm's own initial state. The 64-byte implementation ID and the placeholder measurement values are expected artifacts of the course's prototype RMM.

A practical observation: the entire experiment ran inside Docker on WSL 2 without any physical Arm hardware — the FVP model implements RME, the Realm world and the GPC checks entirely in software — and the loop-mount workflow (`rootfs.ext4` → `test_vm.img`) for exchanging files with the FVP disk worked reliably in both directions.

## 5 Conclusion

This lab constructed and validated the Arm CCA secure boot stack from source on the FVP, analyzed from the boot log and the source code how BL2 dispatches GPT initialization (`arm_bl2_setup.c`) and how the KVM hypervisor dispatches RMIs (`rme.c` via the SMC wrappers of `rmi_cmds.h`), launched a Realm VM with kvmtool, retrieved and inspected its CCA attestation token with `evcli`, and finally executed a statically linked AArch64 application inside the Realm — demonstrating end-to-end that a confidential VM in the CCA Realm world can run arbitrary software while remaining isolated from, yet managed by, the Normal-world host.
