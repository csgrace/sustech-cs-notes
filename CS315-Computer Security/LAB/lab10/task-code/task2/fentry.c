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
