#include "vm.h"
#include "riscv.h"
#include "memlayout.h"
#include "string.h"
#include "proc.h" 

static int access_ok(struct mm* mm, uint64 addr, uint64 len) {
	// Assignment 2: Your code here
    // 用户空间地址范围：0x0000_0000_0000_0000 到 0x0000_003f_ffff_ffff
    // 即地址必须小于 MAXVA (2^38 = 256 GiB)
    if (addr >= MAXVA) {
        return 0;  // 地址超出用户空间范围
    }
    // 检查地址 + 长度是否溢出，或超出用户空间边界
    if (addr + len > MAXVA || addr + len < addr) {
        return 0;  // 溢出或超出用户空间
    }
	return 1;
} 

static void begin_user_access() {
	// Assignment 2: Your code here
    uint64 x = r_sstatus();
    x |=SSTATUS_SUM;
    w_sstatus(x);
}

static void end_user_access() {
	// Assignment 2: Your code here
    uint64 x = r_sstatus();
    x &= ~SSTATUS_SUM;
    w_sstatus(x);
}

// Copy from kernel to user.
// Copy len bytes from src to virtual address dstva in a given page table.
// Return 0 on success, -1 on error.
int copy_to_user(struct mm *mm, uint64 __user dstva, char *src, uint64 len) {
    if (!access_ok(mm, dstva, len)) return -EINVAL;
    
    struct proc *p = curr_proc();
    acquire(&p->lock);
    p->in_uaccess = 1;
    release(&p->lock);
    
    begin_user_access();
    memmove((void *)dstva, src, len);
    end_user_access();
    
    acquire(&p->lock);
    p->in_uaccess = 0;
    release(&p->lock);
    
    return 0;
}

// Copy from user to kernel.
// Copy len bytes to dst from virtual address srcva in a given page table.
// Return 0 on success, -1 on error.
int copy_from_user(struct mm *mm, char *dst, uint64 __user srcva, uint64 len) {
    if (!access_ok(mm, srcva, len)) {
        return -EINVAL;
    }
    // 开启 SUM (Supervisor User Memory) 权限，允许内核直接访问用户态内存
    begin_user_access();
    // 直接使用 memmove 进行内存拷贝，由 MMU 和 TLB 完成地址翻译
    memmove(dst, (void *)srcva, len);
    // 关闭 SUM 权限，恢复内核只能访问内核内存的状态
    end_user_access();

    return 0;
}

// Copy a null-terminated string from user to kernel.
// Copy bytes to dst from virtual address srcva in a given page table,
// until a '\0', or max.
// Return 0 on success, -1 on error.
int copystr_from_user(struct mm *mm, char *dst, uint64 __user srcva, uint64 max) {
    uint64 n, va0, pa0, kva0;
    int got_null = 0, len = 0;

    while (got_null == 0 && max > 0) {
        va0 = PGROUNDDOWN(srcva);
        pa0 = walkaddr(mm, va0);
        if (pa0 == 0)
            return -EINVAL;
        n = PGSIZE - (srcva - va0);
        if (n > max)
            n = max;

        kva0    = PA_TO_KVA(pa0);
        char *p = (char *)(kva0 + (srcva - va0));
        while (n > 0) {
            if (*p == '\0') {
                *dst     = '\0';
                got_null = 1;
                break;
            } else {
                *dst = *p;
            }
            --n;
            --max;
            p++;
            dst++;
            len++;
        }

        srcva = va0 + PGSIZE;
    }
    if (got_null) {
        return 0;
    } else {
        return -1;
    }
}
