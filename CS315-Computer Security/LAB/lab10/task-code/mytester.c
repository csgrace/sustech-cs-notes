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
