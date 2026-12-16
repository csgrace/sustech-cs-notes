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
