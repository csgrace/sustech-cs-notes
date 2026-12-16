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
