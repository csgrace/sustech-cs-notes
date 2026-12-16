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
