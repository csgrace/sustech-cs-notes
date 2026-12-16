#include <linux/module.h>
#include <linux/kernel.h>
#include <linux/init.h>
#include <linux/io.h>
#include <linux/slab.h>
#include <linux/smp.h>

#define DEBUG_REGISTER_ADDR 0x40030000
#define DEBUG_REGISTER_SIZE 0x1000

#define CTI_REGISTER_ADDR 0x40038000
#define CTI_REGISTER_SIZE 0x1000

#define EDLAR_OFFSET 0xFB0
#define OSLAR_OFFSET 0x300

#define EDLAR_UNLOCK_VALUE 0xC5ACCE55
#define OSLAR_UNLOCK_VALUE 0x00000000
#define DBGDTRRX_OFFSET 0x80
#define EDITR_OFFSET 0x84
#define EDSCR_OFFSET 0x88
#define DBGDTRTX_OFFSET 0x8C
#define EDRCR_OFFSET 0x90
#define STATUS 0x3F
#define ERR (1 << 6)
#define HDE (1 << 14)
#define ITE (1 << 24)
#define CSE (1 << 2)
#define CTICONTROL_OFFSET 0x00
#define CTIINTACK_OFFSET 0x10
#define CTIAPPPULSE_OFFSET 0x1C
#define CTIOUTEN0_OFFSET 0xA0
#define CTIOUTEN1_OFFSET 0xA4
#define CTITRIGOUTSTATUS_OFFSET 0x134
#define CTIGATE_OFFSET 0x140
#define GLBEN (1 << 0)
#define ACK0 (1 << 0)
#define ACK1 (1 << 1)
#define APPPULSE0 (1 << 0)
#define APPPULSE1 (1 << 1)
#define OUTEN0 (1 << 0)
#define OUTEN1 (1 << 1)
#define TROUT0 (1 << 0)
#define TROUT1 (1 << 1)
#define GATE0 (1 << 0)
#define GATE1 (1 << 1)
#define NON_DEBUG 0x02
#define HLT_BY_DEBUG_REQUEST 0x13

struct nailgun_param {
    void __iomem *debug_register;
    void __iomem *cti_register;
};

static void execute_ins_via_itr(void __iomem *debug, u32 ins)
{
    u32 reg;

    iowrite32(CSE, debug + EDRCR_OFFSET);
    iowrite32(ins, debug + EDITR_OFFSET);

    reg = ioread32(debug + EDSCR_OFFSET);
    while ((reg & ITE) != ITE)
        reg = ioread32(debug + EDSCR_OFFSET);

    if ((reg & ERR) == ERR)
        printk(KERN_ERR "Instruction failed: 0x%08x EDSCR: 0x%08x\n", ins, reg);
}
static u32 save_register(void __iomem *debug, u32 ins)
{
    execute_ins_via_itr(debug, ins);
    execute_ins_via_itr(debug, 0x0e15ee00);
    return ioread32(debug + DBGDTRTX_OFFSET);
}
static void restore_register(void __iomem *debug, u32 ins, u32 val)
{
    iowrite32(val, debug + DBGDTRRX_OFFSET);
    execute_ins_via_itr(debug, 0x0e15ee10);
    execute_ins_via_itr(debug, ins);
}
static void read_scr(void *addr)
{
    u32 reg, r0_old, dlr_old, scr = 0;
    struct nailgun_param *param = addr;
    u32 wait_count = 0;
    u32 cti_wait_count = 0;

    printk(KERN_INFO "Step 1: Unlock debug and cross trigger registers\n");
    iowrite32(EDLAR_UNLOCK_VALUE, param->debug_register + EDLAR_OFFSET);
    iowrite32(EDLAR_UNLOCK_VALUE, param->cti_register + EDLAR_OFFSET);
    iowrite32(OSLAR_UNLOCK_VALUE, param->debug_register + OSLAR_OFFSET);
    iowrite32(OSLAR_UNLOCK_VALUE, param->cti_register + OSLAR_OFFSET);

    printk(KERN_INFO "Step 2: Enable halting debug\n");
    reg = ioread32(param->debug_register + EDSCR_OFFSET);
    reg |= HDE;
    iowrite32(reg, param->debug_register + EDSCR_OFFSET);

    printk(KERN_INFO "Step 3: Halt the target processor\n");
    iowrite32(GLBEN, param->cti_register + CTICONTROL_OFFSET);
    reg = ioread32(param->cti_register + CTIGATE_OFFSET);
    reg &= ~GATE0;
    iowrite32(reg, param->cti_register + CTIGATE_OFFSET);
    reg = ioread32(param->cti_register + CTIOUTEN0_OFFSET);
    reg |= OUTEN0;
    iowrite32(reg, param->cti_register + CTIOUTEN0_OFFSET);
    reg = ioread32(param->cti_register + CTIAPPPULSE_OFFSET);
    reg |= APPPULSE0;
    iowrite32(reg, param->cti_register + CTIAPPPULSE_OFFSET);

    printk(KERN_INFO "Step 4: Wait the target processor to halt\n");
    reg = ioread32(param->debug_register + EDSCR_OFFSET);
    while ((reg & STATUS) != HLT_BY_DEBUG_REQUEST && wait_count++ < 1000000) {
        cpu_relax();
        reg = ioread32(param->debug_register + EDSCR_OFFSET);
    }
    if ((reg & STATUS) != HLT_BY_DEBUG_REQUEST) {
        printk(KERN_ERR "Step 4 timeout: EDSCR=0x%08x\n", reg);
        return;
    }

    reg = ioread32(param->cti_register + CTIINTACK_OFFSET);
    reg |= ACK0;
    iowrite32(reg, param->cti_register + CTIINTACK_OFFSET);
    reg = ioread32(param->cti_register + CTITRIGOUTSTATUS_OFFSET);
    while ((reg & TROUT0) && cti_wait_count++ < 1000000) {
        cpu_relax();
        reg = ioread32(param->cti_register + CTITRIGOUTSTATUS_OFFSET);
    }
    if (reg & TROUT0) {
        printk(KERN_ERR "CTI output timeout: status=0x%08x\n", reg);
        return;
    }

    printk(KERN_INFO "Step 5: Save context\n");
    execute_ins_via_itr(param->debug_register, 0x0e15ee00);
    r0_old = ioread32(param->debug_register + DBGDTRTX_OFFSET);
    dlr_old = save_register(param->debug_register, 0x0f35ee74);

    printk(KERN_INFO "Step 6: Switch to EL3\n");
    execute_ins_via_itr(param->debug_register, 0x8003f78f);

    printk(KERN_INFO "Step 7: Read SCR\n");
    execute_ins_via_itr(param->debug_register, 0x1F11EE11);
    execute_ins_via_itr(param->debug_register, 0x1E15EE00);
    scr = ioread32(param->debug_register + DBGDTRTX_OFFSET);
    printk(KERN_INFO "Step 8: Restore context\n");
    restore_register(param->debug_register, 0x0f35ee64, dlr_old);
    iowrite32(r0_old, param->debug_register + DBGDTRRX_OFFSET);
    execute_ins_via_itr(param->debug_register, 0x0e15ee10);

    printk(KERN_INFO "Step 9: Send restart request\n");
    reg = ioread32(param->cti_register + CTIGATE_OFFSET);
    reg &= ~GATE1;
    iowrite32(reg, param->cti_register + CTIGATE_OFFSET);
    reg = ioread32(param->cti_register + CTIOUTEN1_OFFSET);
    reg |= OUTEN1;
    iowrite32(reg, param->cti_register + CTIOUTEN1_OFFSET);
    reg = ioread32(param->cti_register + CTIAPPPULSE_OFFSET);
    reg |= APPPULSE1;
    iowrite32(reg, param->cti_register + CTIAPPPULSE_OFFSET);

    printk(KERN_INFO "Step 10: Wait the target processor to restart\n");
    reg = ioread32(param->debug_register + EDSCR_OFFSET);
    while ((reg & STATUS) != NON_DEBUG && wait_count++ < 2000000) {
        cpu_relax();
        reg = ioread32(param->debug_register + EDSCR_OFFSET);
    }

    printk(KERN_INFO "All done! The value of SCR is 0x%08x\n", scr);
}

static int __init nailgun_init(void)
{
    struct nailgun_param *param;

    param = kmalloc(sizeof(*param), GFP_KERNEL);
    if (!param)
        return -ENOMEM;

    param->debug_register =
        ioremap(DEBUG_REGISTER_ADDR, DEBUG_REGISTER_SIZE);
    param->cti_register =
        ioremap(CTI_REGISTER_ADDR, CTI_REGISTER_SIZE);

    if (!param->debug_register || !param->cti_register) {
        printk(KERN_ERR "ioremap failed\n");

        if (param->cti_register)
            iounmap(param->cti_register);
        if (param->debug_register)
            iounmap(param->debug_register);

        kfree(param);
        return -ENOMEM;
    }

    smp_call_function_single(1, read_scr, param, 1);

    iounmap(param->cti_register);
    iounmap(param->debug_register);
    kfree(param);

    return 0;
}

static void __exit nailgun_exit(void)
{
    printk(KERN_INFO "Goodbye!\n");
}

module_init(nailgun_init);
module_exit(nailgun_exit);

MODULE_LICENSE("GPL");
