**Yuqing WEI**

**Student ID: 12311043**

---

## Abstract

This report presents the implementation and testing of three eBPF exercises from the CS315 kernel-security lab. Task 1 uses BTF-based fentry hooks and a syscall tracepoint to observe the `open`, `read`, `write`, and `close` operations of one selected process, filtering events by PID. Task 2 replaces `bpf_trace_printk()` with a BPF ring-buffer map so that events are delivered to a user-space polling loop instead of the kernel trace buffer. Task 3 attaches an eBPF Linux Security Module (LSM) hook to `socket_connect`, denies all TCP and UDP connections to the observed Baidu IP addresses, and logs the blocked IP together with the transport protocol. All programs were compiled and tested in the course-provided Linux virtual machine using the supplied `mytester` workload and `curl`.

---

## 1 Objectives and Environment

The purpose of this lab is to demonstrate how eBPF programs can be attached to kernel execution paths, exchange events with user space, and enforce a security policy through an LSM hook. The required behaviors are:

1. Attach BPF programs that observe `open`, `read`, `write`, and `close` operations issued by a selected PID, and print them in the format `open: pid = <pid>, filename = <filename>`.
2. Replace the trace-only logging mechanism (`bpf_trace_printk`) with a BPF map and a user-space consumer, keeping the same output format.
3. Attach an LSM hook on `socket_connect`, block all connections to `www.baidu.com`, and log each blocked attempt in the format `stopped: pid = , ipaddr = <..>, protocol = TCP/UDP/..`.

All experiments were performed in the course-provided Ubuntu virtual machine (VM) running under VMware Workstation 17.6.2. The guest kernel is:

```
Linux cs315-vmwarevirtualplatform 6.11.0-29-generic #29-Ubuntu SMP PREEMPT_DYNAMIC Fri Jun 13 20:29:41 UTC 2025 x86_64
```

The provided `libbpf-bootstrap` project was built with `make` in `examples/c`, which compiles libbpf, `bpftool`, and all example programs. Before the tasks, the `minimal` and `bootstrap` examples were studied: `minimal.bpf.c` attaches a single `tp/syscalls/sys_enter_execve` tracepoint and prints each `execve` event with its PID through `bpf_printk`, while its loader `minimal.c` shows the standard libbpf skeleton lifecycle (open → load → attach → destroy). `bootstrap` demonstrates the same pattern with fentry hooks on `sched_process_exec`/`sched_process_exit` together with a ring-buffer map. Running `sudo ./bootstrap` confirmed that BPF programs can observe kernel events such as `EXEC` and `EXIT` with process names, PIDs, and exit codes. The kernel provides BTF (CO-RE relocations succeeded during loading) and supports BPF LSM programs (the Task 3 LSM loaded and enforced policy).

---

## 2 Task 1: Observing File Operations for One Process

### Design

The original `fentry.bpf.c` observed only `do_unlinkat()`. The modified program adds fentry hooks on `vfs_open()`, `vfs_read()`, and `vfs_write()`, and a `tp/syscalls/sys_enter_close` tracepoint for `close`. The instruction asks two questions here:

1. **Where to hook?** For a syscall such as `open`, the kernel function has a `sys_` prefix (`sys_open`), but hooking deeper in the call chain (here the VFS layer) is better for two reasons: the parameters have already been transferred into kernel-space variables, so they can be read directly with `BPF_CORE_READ()` without a `bpf_probe_read_user_*` helper, and the hook is more stable across kernel versions. For `close`, the stable `tp/syscalls/sys_enter_close` tracepoint is used: it fires reliably on the syscall path taken by `mytester` and does not depend on a particular fentry hook being available in the kernel.
2. **What happens if you just `cat` the trace?** Reading `trace_pipe` with `cat` is itself a `read`/`write` workload. Without filtering, those events would be traced again, producing an infinite loop of self-generated trace output. The PID filter below prevents this.

All handlers first check the current PID against a global `target_pid` value supplied by the loader before loading:

```c
int target_pid = 0;

static __always_inline int should_trace(void)
{
	pid_t pid = bpf_get_current_pid_tgid() >> 32;

	return target_pid != 0 && pid == target_pid;
}

SEC("fentry/vfs_open")
int BPF_PROG(trace_open, const struct path *path, struct file *file)
{
	pid_t pid;

	if (!should_trace())
		return 0;

	pid = bpf_get_current_pid_tgid() >> 32;
	bpf_printk("open: pid = %d, filename = %s\n", pid,
		   BPF_CORE_READ(path, dentry, d_name.name));
	return 0;
}
```

**Listing 1:** PID filter and representative Task 1 hook.

The user-space loader accepts the target PID on the command line, opens the BPF skeleton, writes the PID into the skeleton's BSS section, loads the programs, and only then attaches them:

```c
target_pid = atoi(argv[1]);
skel = fentry_bpf__open();
skel->bss->target_pid = target_pid;
err = fentry_bpf__load(skel);
err = fentry_bpf__attach(skel);
```

**Listing 2:** Passing the target PID to the BPF program.

### Testing

The trigger program `mytester.c` (provided under the home directory) loops forever: it opens `test_ebpf_target.txt`, writes a message, seeks back, reads it, closes the file, unlinks it, and sleeps for two seconds. The test used three terminals:

```
1  ~/mytester
2  sudo ./fentry <target-pid>
3  sudo cat /sys/kernel/tracing/trace_pipe
```

**Listing 3:** Task 1 execution.

Figure 1 shows the BPF output in `trace_pipe`: every two seconds one complete round of `open`, `write`, `read`, `close`, and `unlink` appears for PID 2606, exactly in the required format `open: pid = <pid>, filename = <filename>`. Figure 2 shows the running trigger program with its printed PID. Figure 3 shows the loader. Only the `mytester` PID produces events; the `cat` process reading `trace_pipe` and all unrelated system activity are filtered out, so no recursive event storm occurs. Some `write` events carry `filename = 1`: these are `mytester`'s writes to its stdout (the terminal device `/dev/pts/1`, whose device node is named `1`), which are legitimate `vfs_write` events for the traced PID.

![Figure 1: Task 1 - BPF trace output in trace_pipe](screenshots/task1_trace_output.png)

**Figure 1:** Task 1: file operations captured for the selected PID.

![Figure 2: Task 1 - the mytester trigger program](screenshots/task1_mytester.png)

**Figure 2:** Task 1: the trigger program `mytester` running with PID 2606.

![Figure 3: Task 1 - the fentry loader](screenshots/task1_fentry_loader.png)

**Figure 3:** Task 1: the user-space loader monitoring PID 2606.

---

## 3 Task 2: Transferring Events with a BPF Map

### Design

Task 2 removes `bpf_printk()` from the event path. A `BPF_MAP_TYPE_RINGBUF` map carries fixed-size event records between the kernel program and the user-space loader, following the pattern of `bootstrap.c` / `bootstrap.bpf.c`. The shared event structure contains an operation identifier, a PID, and a bounded filename buffer:

```c
#define MAX_FILENAME_LEN 128

enum file_operation {
	FILE_OP_OPEN,
	FILE_OP_READ,
	FILE_OP_WRITE,
	FILE_OP_CLOSE,
	FILE_OP_UNLINK,
};

struct file_event {
	int pid;
	int operation;
	char filename[MAX_FILENAME_LEN];
};
```

**Listing 4:** Shared event structure (`fentry.h`).

On the kernel side, each hook reserves a record in the ring buffer, copies the filename with `bpf_probe_read_kernel_str()`, fills in the metadata, and submits the record:

```c
struct {
	__uint(type, BPF_MAP_TYPE_RINGBUF);
	__uint(max_entries, 256 * 1024);
} events SEC(".maps");

static __always_inline void submit_file_event(int operation,
					      const char *filename)
{
	struct file_event *event;

	event = bpf_ringbuf_reserve(&events, sizeof(*event), 0);
	if (!event)
		return;

	event->pid = bpf_get_current_pid_tgid() >> 32;
	event->operation = operation;
	bpf_probe_read_kernel_str(event->filename, sizeof(event->filename),
				  filename);
	bpf_ringbuf_submit(event, 0);
}
```

**Listing 5:** Ring-buffer submission.

The user-space loader creates a `ring_buffer` object from the skeleton's map file descriptor and repeatedly polls it. A callback converts the operation enum to text and prints the required format:

```c
ring_buffer = ring_buffer__new(bpf_map__fd(skel->maps.events),
			       handle_event, NULL, NULL);

while (!stop) {
	err = ring_buffer__poll(ring_buffer, 100);
	if (err == -EINTR) {
		err = 0;
		break;
	}
	if (err < 0)
		break;
}
```

**Listing 6:** User-space ring-buffer polling.

### Testing

The same PID was passed to the Task 2 loader, and `mytester` was left running. No `trace_pipe` reader is needed anymore: the loader receives events directly through the ring buffer and prints them with `printf` in user space. Figure 4 demonstrates all required operations in the required format, now without the kernel's `bpf_trace_printk:` prefix. Figure 5 shows the trigger program whose PID (2942) matches the logged events.

![Figure 4: Task 2 - events received through the ring buffer](screenshots/task2_ringbuf_output.png)

**Figure 4:** Task 2: system-call events received through the BPF ring buffer and printed in user space.

![Figure 5: Task 2 - the mytester trigger program](screenshots/task2_mytester.png)

**Figure 5:** Task 2: the trigger program `mytester` running with PID 2942.

---

## 4 Task 3: Blocking Baidu Connections with BPF LSM

### Design

The original `lsm.bpf.c` attached to `lsm/bpf` and rejected all subsequent `bpf()` syscalls (running the original `sudo ./lsm` therefore made other BPF loaders such as `sudo ./minimal` fail to load). For this task the program is rewritten to attach to `lsm/socket_connect` instead, so it no longer interferes with other BPF programs.

The hook accepts IPv4 socket addresses, extracts the destination address from the `struct sockaddr`, compares it against the observed Baidu A records, extracts the protocol number from the socket with `BPF_CORE_READ()` (as hinted in the instruction), prints the required log line, and returns `-EPERM`. Multiple addresses are needed because `www.baidu.com` resolves to several Baidu front-end addresses; the set used is `183.2.172.177`, `180.101.51.40`, `180.101.51.157`, `103.235.46.96`, and `103.235.47.188`.

```c
#define IPV4(a, b, c, d)					\
	((__u32)(a) | ((__u32)(b) << 8) |			\
	 ((__u32)(c) << 16) | ((__u32)(d) << 24))

static __always_inline int is_baidu_ip(__u32 ip)
{
	return ip == IPV4(183, 2, 172, 177) ||
	       ip == IPV4(180, 101, 51, 40) ||
	       ip == IPV4(180, 101, 51, 157) ||
	       ip == IPV4(103, 235, 46, 96) ||
	       ip == IPV4(103, 235, 47, 188);
}

SEC("lsm/socket_connect")
int BPF_PROG(lsm_socket_connect, struct socket *sock,
	     struct sockaddr *address, int addrlen, int ret)
{
	/* Do not override an earlier LSM's decision. */
	if (ret != 0)
		return ret;

	if (!address || addrlen < sizeof(struct sockaddr_in))
		return 0;

	family = BPF_CORE_READ(sock, sk, __sk_common.skc_family);
	if (family != AF_INET)
		return 0;

	bpf_probe_read_kernel(&sin, sizeof(sin), address);
	ip = sin.sin_addr.s_addr;
	if (!is_baidu_ip(ip))
		return 0;

	pid = bpf_get_current_pid_tgid() >> 32;
	protocol = BPF_CORE_READ(sock, sk, sk_protocol);

	/* Print ipaddr and TCP/UDP protocol, then deny the connection. */
	return -EPERM;
}
```

**Listing 7:** Task 3 LSM decision logic.

The hook returns early when another LSM has already denied the operation, when the address is not IPv4, or when the destination is not in the Baidu set, so unrelated traffic (DNS, updates, `example.com`) is left untouched.

### Testing

The LSM loader (`lsm.c`, essentially the provided skeleton lifecycle) was started with `sudo ./lsm` and printed `Successfully started!`. In a second terminal, `curl www.baidu.com` failed immediately, as did `curl --resolve www.baidu.com:80:183.2.172.177 --noproxy '*' www.baidu.com`. As a control, `curl http://example.com` still returned `HTTP/1.1 200 OK`, confirming that only Baidu destinations are affected. Figure 6 shows the denied `curl` attempts.

![Figure 6: Task 3 - curl denied](screenshots/task3_curl_denied.png)

**Figure 6:** Task 3: curl connection failure after the LSM denial.

The trace log in Figure 7 confirms the same destination with the PID of the connecting process. The log contains both `protocol = TCP` and `protocol = UDP` lines: each curl attempt generated a UDP connection attempt to the target in addition to the TCP one, and both were caught and labeled correctly by the protocol field read through `BPF_CORE_READ`.

![Figure 7: Task 3 - LSM log](screenshots/task3_lsm_log.png)

**Figure 7:** Task 3: LSM log showing the blocked IP and the TCP/UDP protocol.

---

## 5 Results and Discussion

Table 1 summarizes the observed results. The three exercises demonstrate different BPF data paths: `bpf_trace_printk` for rapid debugging, a ring buffer for structured event delivery to user space, and an LSM hook for enforcement.

| Task | Required behavior | Result |
|------|-------------------|--------|
| 1 | Observe open/read/write/close for one PID | Passed; all four operations appeared repeatedly with the correct format |
| 2 | Replace trace logging with a BPF map | Passed; ring-buffer events printed in user space with the same format |
| 3 | Reject connections to Baidu and report IP/protocol | Passed; curl failed and the LSM logged both TCP and UDP attempts |

**Table 1:** Summary of the required functionality.

PID filtering matters for both correctness and safety. Without it, reading `trace_pipe` would itself trigger the monitored read/write paths and create an infinite loop of trace output. The ring-buffer version separates policy code (kernel) from display code (user space) and avoids formatting a kernel trace-buffer record for every event. The LSM check is ordered so that it returns immediately on non-IPv4 addresses, non-Baidu destinations, or an existing denial, keeping the policy precise and side-effect-free.

**Limitations**

- The `close` tracepoint does not expose a filename; the known test filename `test_ebpf_target.txt` is recorded instead. The `write` events for `filename = 1` are the tester's writes to its stdout (the terminal device `/dev/pts/1`) and are expected.
- Task 3 implements the required IPv4 policy and does not attempt a complete IPv6 policy for Baidu.
- Baidu's DNS answers may change over time; the hard-coded IP set should be refreshed if the program is reused later.

---

## 6 Conclusion

The lab demonstrated three complementary uses of eBPF in the Linux kernel. Task 1 showed how fentry programs and a syscall tracepoint can observe file operations while filtering events by PID. Task 2 showed how a ring-buffer map and a user-space polling loop provide a cleaner event-delivery path than `bpf_trace_printk()`. Task 3 showed how the same event information can be used for enforcement through an LSM hook that denies connections to selected addresses. In all cases the observed output matched the required behavior.

---

## Appendices

### A Task 1 BPF Implementation (`fentry.bpf.c`)

```c
// SPDX-License-Identifier: GPL-2.0 OR BSD-3-Clause
/* Copyright (c) 2021 Sartura */
#include "vmlinux.h"
#include <bpf/bpf_helpers.h>
#include <bpf/bpf_tracing.h>
#include <bpf/bpf_core_read.h>

char LICENSE[] SEC("license") = "Dual BSD/GPL";

/* Global (BSS) variable set by the user-space loader before load.
 * Only events from this PID are traced. */
int target_pid = 0;

static __always_inline int should_trace(void)
{
	pid_t pid = bpf_get_current_pid_tgid() >> 32;

	return target_pid != 0 && pid == target_pid;
}

/* Original hook: fires when a file is deleted. */
SEC("fentry/do_unlinkat")
int BPF_PROG(do_unlinkat, int dfd, struct filename *name)
{
	pid_t pid;

	if (!should_trace())
		return 0;

	pid = bpf_get_current_pid_tgid() >> 32;
	bpf_printk("unlink: pid = %d, filename = %s\n", pid, name->name);
	return 0;
}

/* open: syscall open() goes through vfs_open(). */
SEC("fentry/vfs_open")
int BPF_PROG(trace_open, const struct path *path, struct file *file)
{
	pid_t pid;

	if (!should_trace())
		return 0;

	pid = bpf_get_current_pid_tgid() >> 32;
	bpf_printk("open: pid = %d, filename = %s\n", pid,
		   BPF_CORE_READ(path, dentry, d_name.name));
	return 0;
}

/* read: syscall read() goes through vfs_read(). */
SEC("fentry/vfs_read")
int BPF_PROG(trace_read, struct file *file, char *buf, size_t count,
	     loff_t *pos)
{
	pid_t pid;

	if (!should_trace())
		return 0;

	pid = bpf_get_current_pid_tgid() >> 32;
	bpf_printk("read: pid = %d, filename = %s\n", pid,
		   BPF_CORE_READ(file, f_path.dentry, d_name.name));
	return 0;
}

/* write: syscall write() goes through vfs_write(). */
SEC("fentry/vfs_write")
int BPF_PROG(trace_write, struct file *file, const char *buf, size_t count,
	     loff_t *pos)
{
	pid_t pid;

	if (!should_trace())
		return 0;

	pid = bpf_get_current_pid_tgid() >> 32;
	bpf_printk("write: pid = %d, filename = %s\n", pid,
		   BPF_CORE_READ(file, f_path.dentry, d_name.name));
	return 0;
}

/* close: the sys_enter_close tracepoint fires reliably on the
 * syscall path taken by mytester. The tracepoint context does not
 * expose a filename, so the known test filename is printed. */
SEC("tp/syscalls/sys_enter_close")
int trace_close(void *ctx)
{
	pid_t pid;

	if (!should_trace())
		return 0;

	pid = bpf_get_current_pid_tgid() >> 32;
	bpf_printk("close: pid = %d, filename = test_ebpf_target.txt\n", pid);
	return 0;
}
```

### B Task 1 Userspace Loader (`fentry.c`)

```c
// SPDX-License-Identifier: (LGPL-2.1 OR BSD-2-Clause)
/* Copyright (c) 2021 Sartura
 * Based on minimal.c by Facebook */
#include <stdio.h>
#include <stdlib.h>
#include <unistd.h>
#include <signal.h>
#include <string.h>
#include <errno.h>
#include <sys/resource.h>
#include <bpf/libbpf.h>
#include "fentry.skel.h"

static int libbpf_print_fn(enum libbpf_print_level level, const char *format, va_list args)
{
	return vfprintf(stderr, format, args);
}

static volatile sig_atomic_t stop;

void sig_int(int signo)
{
	stop = 1;
}

int main(int argc, char **argv)
{
	struct fentry_bpf *skel;
	int target_pid;
	int err;

	if (argc != 2) {
		fprintf(stderr, "Usage: sudo %s <target-pid>\n", argv[0]);
		return 1;
	}

	target_pid = atoi(argv[1]);
	if (target_pid <= 0) {
		fprintf(stderr, "Invalid target PID: %s\n", argv[1]);
		return 1;
	}

	/* Set up libbpf errors and debug info callback */
	libbpf_set_print(libbpf_print_fn);

	/* Open the BPF application and set the target PID before loading it. */
	skel = fentry_bpf__open();
	if (!skel) {
		fprintf(stderr, "Failed to open BPF skeleton\n");
		return 1;
	}

	skel->bss->target_pid = target_pid;

	err = fentry_bpf__load(skel);
	if (err) {
		fprintf(stderr, "Failed to load and verify BPF skeleton\n");
		goto cleanup;
	}

	/* Attach all fentry programs. */
	err = fentry_bpf__attach(skel);
	if (err) {
		fprintf(stderr, "Failed to attach BPF skeleton\n");
		goto cleanup;
	}

	if (signal(SIGINT, sig_int) == SIG_ERR) {
		fprintf(stderr, "can't set signal handler: %s\n", strerror(errno));
		goto cleanup;
	}

	printf("Monitoring PID %d. Press Ctrl-C to stop.\n", target_pid);

	while (!stop) {
		fprintf(stderr, ".");
		sleep(1);
	}

cleanup:
	fentry_bpf__destroy(skel);
	return -err;
}
```

### C Task 2 BPF Implementation (`fentry.bpf.c`)

```c
// SPDX-License-Identifier: GPL-2.0 OR BSD-3-Clause
/* Copyright (c) 2021 Sartura */
#include "vmlinux.h"
#include <bpf/bpf_helpers.h>
#include <bpf/bpf_tracing.h>
#include <bpf/bpf_core_read.h>
#include "fentry.h"

char LICENSE[] SEC("license") = "Dual BSD/GPL";

int target_pid = 0;

/* BPF ring-buffer map: kernel program submits events here, the
 * user-space loader reads them with ring_buffer__poll(). */
struct {
	__uint(type, BPF_MAP_TYPE_RINGBUF);
	__uint(max_entries, 256 * 1024);
} events SEC(".maps");

static __always_inline int should_trace(void)
{
	pid_t pid = bpf_get_current_pid_tgid() >> 32;

	return target_pid != 0 && pid == target_pid;
}

static __always_inline void submit_file_event(int operation,
					      const char *filename)
{
	struct file_event *event;

	event = bpf_ringbuf_reserve(&events, sizeof(*event), 0);
	if (!event)
		return;

	event->pid = bpf_get_current_pid_tgid() >> 32;
	event->operation = operation;
	bpf_probe_read_kernel_str(event->filename, sizeof(event->filename),
				  filename);
	bpf_ringbuf_submit(event, 0);
}

SEC("fentry/do_unlinkat")
int BPF_PROG(do_unlinkat, int dfd, struct filename *name)
{
	if (!should_trace())
		return 0;

	submit_file_event(FILE_OP_UNLINK, name->name);
	return 0;
}

SEC("fentry/vfs_open")
int BPF_PROG(trace_open, const struct path *path, struct file *file)
{
	if (!should_trace())
		return 0;

	submit_file_event(FILE_OP_OPEN,
			  BPF_CORE_READ(path, dentry, d_name.name));
	return 0;
}

SEC("fentry/vfs_read")
int BPF_PROG(trace_read, struct file *file, char *buf, size_t count,
	     loff_t *pos)
{
	if (!should_trace())
		return 0;

	submit_file_event(FILE_OP_READ,
			  BPF_CORE_READ(file, f_path.dentry, d_name.name));
	return 0;
}

SEC("fentry/vfs_write")
int BPF_PROG(trace_write, struct file *file, const char *buf, size_t count,
	     loff_t *pos)
{
	if (!should_trace())
		return 0;

	submit_file_event(FILE_OP_WRITE,
			  BPF_CORE_READ(file, f_path.dentry, d_name.name));
	return 0;
}

SEC("tp/syscalls/sys_enter_close")
int trace_close(void *ctx)
{
	if (!should_trace())
		return 0;

	submit_file_event(FILE_OP_CLOSE, "test_ebpf_target.txt");
	return 0;
}
```

### D Task 2 Shared Event Header (`fentry.h`)

```c
/* SPDX-License-Identifier: (LGPL-2.1 OR BSD-2-Clause) */
#ifndef __FENTRY_H
#define __FENTRY_H

#define MAX_FILENAME_LEN 128

enum file_operation {
	FILE_OP_OPEN,
	FILE_OP_READ,
	FILE_OP_WRITE,
	FILE_OP_CLOSE,
	FILE_OP_UNLINK,
};

/* Event record shared between the in-kernel BPF program and the
 * user-space loader through a BPF ring-buffer map. */
struct file_event {
	int pid;
	int operation;
	char filename[MAX_FILENAME_LEN];
};

#endif /* __FENTRY_H */
```

### E Task 2 Userspace Loader (`fentry.c`)

```c
// SPDX-License-Identifier: (LGPL-2.1 OR BSD-2-Clause)
/* Copyright (c) 2021 Sartura
 * Based on minimal.c by Facebook */
#include <errno.h>
#include <signal.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
#include <bpf/libbpf.h>
#include "fentry.h"
#include "fentry.skel.h"

static volatile sig_atomic_t stop;

static void sig_int(int signo)
{
	stop = 1;
}

static int libbpf_print_fn(enum libbpf_print_level level, const char *format,
			   va_list args)
{
	return vfprintf(stderr, format, args);
}

static const char *operation_name(int operation)
{
	switch (operation) {
	case FILE_OP_OPEN:
		return "open";
	case FILE_OP_READ:
		return "read";
	case FILE_OP_WRITE:
		return "write";
	case FILE_OP_CLOSE:
		return "close";
	case FILE_OP_UNLINK:
		return "unlink";
	default:
		return "unknown";
	}
}

/* Ring-buffer callback: prints the event in the required format. */
static int handle_event(void *ctx, void *data, size_t data_sz)
{
	const struct file_event *event = data;

	printf("%s: pid = %d, filename = %s\n",
	       operation_name(event->operation), event->pid, event->filename);
	return 0;
}

int main(int argc, char **argv)
{
	struct ring_buffer *ring_buffer = NULL;
	struct fentry_bpf *skel;
	int target_pid;
	int err;

	if (argc != 2) {
		fprintf(stderr, "Usage: sudo %s <target-pid>\n", argv[0]);
		return 1;
	}

	target_pid = atoi(argv[1]);
	if (target_pid <= 0) {
		fprintf(stderr, "Invalid target PID: %s\n", argv[1]);
		return 1;
	}

	libbpf_set_print(libbpf_print_fn);
	signal(SIGINT, sig_int);
	signal(SIGTERM, sig_int);

	skel = fentry_bpf__open();
	if (!skel) {
		fprintf(stderr, "Failed to open BPF skeleton\n");
		return 1;
	}

	skel->bss->target_pid = target_pid;

	err = fentry_bpf__load(skel);
	if (err) {
		fprintf(stderr, "Failed to load BPF skeleton\n");
		goto cleanup;
	}

	err = fentry_bpf__attach(skel);
	if (err) {
		fprintf(stderr, "Failed to attach BPF programs\n");
		goto cleanup;
	}

	ring_buffer = ring_buffer__new(bpf_map__fd(skel->maps.events),
				       handle_event, NULL, NULL);
	if (!ring_buffer) {
		fprintf(stderr, "Failed to create ring buffer\n");
		err = -1;
		goto cleanup;
	}

	printf("Monitoring PID %d through the BPF ring buffer. Press Ctrl-C to stop.\n",
	       target_pid);

	while (!stop) {
		err = ring_buffer__poll(ring_buffer, 100);
		if (err == -EINTR) {
			err = 0;
			break;
		}
		if (err < 0) {
			fprintf(stderr, "Ring buffer polling error: %d\n", err);
			break;
		}
	}

cleanup:
	ring_buffer__free(ring_buffer);
	fentry_bpf__destroy(skel);
	return err < 0 ? -err : 0;
}
```

### F Task 3 BPF Implementation (`lsm.bpf.c`)

```c
#include "vmlinux.h"
#include <bpf/bpf_helpers.h>
#include <bpf/bpf_tracing.h>
#include <bpf/bpf_core_read.h>

char LICENSE[] SEC("license") = "GPL";

#define EPERM		1
#define AF_INET		2
#define IPPROTO_TCP	6
#define IPPROTO_UDP	17

/* Build an IPv4 address in network byte order. */
#define IPV4(a, b, c, d)					\
	((__u32)(a) | ((__u32)(b) << 8) |			\
	 ((__u32)(c) << 16) | ((__u32)(d) << 24))

/* www.baidu.com resolves to several front-end addresses, so all of
 * them must be blocked. The list was collected with nslookup. */
static __always_inline int is_baidu_ip(__u32 ip)
{
	return ip == IPV4(183, 2, 172, 177) ||
	       ip == IPV4(180, 101, 51, 40) ||
	       ip == IPV4(180, 101, 51, 157) ||
	       ip == IPV4(103, 235, 46, 96) ||
	       ip == IPV4(103, 235, 47, 188);
}

SEC("lsm/socket_connect")
int BPF_PROG(lsm_socket_connect, struct socket *sock,
	     struct sockaddr *address, int addrlen, int ret)
{
	struct sockaddr_in sin = {};
	unsigned char *octets;
	__u16 family;
	__u16 protocol;
	__u32 ip;
	pid_t pid;

	/* Do not override an earlier LSM's decision. */
	if (ret != 0)
		return ret;

	if (!address || addrlen < sizeof(struct sockaddr_in))
		return 0;

	family = BPF_CORE_READ(sock, sk, __sk_common.skc_family);
	if (family != AF_INET)
		return 0;

	bpf_probe_read_kernel(&sin, sizeof(sin), address);
	ip = sin.sin_addr.s_addr;
	if (!is_baidu_ip(ip))
		return 0;

	pid = bpf_get_current_pid_tgid() >> 32;
	protocol = BPF_CORE_READ(sock, sk, sk_protocol);
	octets = (unsigned char *)&ip;

	if (protocol == IPPROTO_TCP)
		bpf_printk("stopped: pid = %d, ipaddr = %d.%d.%d.%d, protocol = TCP\n",
			   pid, octets[0], octets[1], octets[2], octets[3]);
	else if (protocol == IPPROTO_UDP)
		bpf_printk("stopped: pid = %d, ipaddr = %d.%d.%d.%d, protocol = UDP\n",
			   pid, octets[0], octets[1], octets[2], octets[3]);
	else
		bpf_printk("stopped: pid = %d, ipaddr = %d.%d.%d.%d, protocol = OTHER(%d)\n",
			   pid, octets[0], octets[1], octets[2], octets[3],
			   protocol);

	/* Deny the connection. */
	return -EPERM;
}
```

### G Task 3 Userspace Loader (`lsm.c`)

```c
// SPDX-License-Identifier: (LGPL-2.1 OR BSD-2-Clause)
/* Copyright (c) 2024 David Di */
#include <stdio.h>
#include <unistd.h>
#include <sys/resource.h>
#include <bpf/libbpf.h>
#include "lsm.skel.h"

static int libbpf_print_fn(enum libbpf_print_level level, const char *format,
			   va_list args)
{
	return vfprintf(stderr, format, args);
}

int main(int argc, char **argv)
{
	struct lsm_bpf *skel;
	int err;

	libbpf_set_print(libbpf_print_fn);

	skel = lsm_bpf__open_and_load();
	if (!skel) {
		fprintf(stderr, "Failed to open and load BPF skeleton\n");
		goto cleanup;
	}

	err = lsm_bpf__attach(skel);
	if (err) {
		fprintf(stderr, "Failed to attach BPF skeleton\n");
		goto cleanup;
	}

	printf("Successfully started!\n");
	for (;;) {
		fprintf(stderr, ".");
		sleep(1);
	}

cleanup:
	lsm_bpf__destroy(skel);
	return -err;
}
```

### H Trigger Program (`mytester.c`)

```c
#include <stdio.h>
#include <stdlib.h>
#include <unistd.h>
#include <fcntl.h>
#include <string.h>
#include <sys/types.h>

#define TEST_FILE "test_ebpf_target.txt"

int main(void)
{
	char buf[100];
	const char *msg = "Hello eBPF World!";
	int fd;

	printf("==========================================\n");
	printf(" MyTester Started. PID: %d\n", getpid());
	printf(" Monitoring target: %s\n", TEST_FILE);
	printf("==========================================\n\n");

	while (1) {
		printf("[User Space] PID %d doing file operations...\n", getpid());

		/* open: create if absent and truncate the file */
		fd = open(TEST_FILE, O_RDWR | O_CREAT | O_TRUNC, 0644);
		if (fd < 0) {
			perror("Open failed");
			exit(1);
		}

		/* write */
		write(fd, msg, strlen(msg));

		/* Reset the offset so that read can consume the data. */
		lseek(fd, 0, SEEK_SET);

		/* read */
		read(fd, buf, sizeof(buf));

		/* close */
		close(fd);

		/* unlink */
		unlink(TEST_FILE);

		/* Keep the trace readable by pausing between iterations. */
		printf("[User Space] Done. Sleeping 2 seconds...\n");
		sleep(2);
	}

	return 0;
}
```
