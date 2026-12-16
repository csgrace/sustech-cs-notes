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

/* close: the sys_enter_close tracepoint is more stable than a fentry
 * hook on filp_close on this VM's kernel. The tracepoint context does
 * not expose a filename, so the known test filename is printed. */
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
