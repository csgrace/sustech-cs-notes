#include "defs.h"
#include "../fs/fs.h"
#include "ext2.h"

extern struct superblock *rootfs;

static struct superblock ext2_sb;

static void ext2_free_inode(struct inode *inode) {
    (void)inode;
}

static struct sb_operations ext2_sb_ops = {
    .free_inode = ext2_free_inode,
    .write_inode = ext2_write_inode,
    .delete_inode = NULL,
};

static struct inode_operations ext2_inode_ops = {
    .lookup = ext2_lookup,
    .create = ext2_create,
    .unlink = ext2_unlink,
    .mkdir = ext2_mkdir,
    .rmdir = ext2_rmdir,
    .mkfifo = ext2_mkfifo,
};

static struct file_operations ext2_regfile_ops = {
    .read = ext2_read,
    .write = ext2_write,
    .close = generic_file_close,
};

static struct file_operations ext2_dirfile_ops = {
    .iterate = ext2_iterate,
    .close = generic_file_close,
};

extern struct file_operations ext2_fifo_ops;

struct inode *ext2_iget(struct superblock *sb, uint32 ino) {
    struct ext2_node *node = NULL;
    extern struct ext2_node *ext2_nodes_find(uint32 ino);
    node = ext2_nodes_find(ino);
    if (node == NULL)
        return NULL;

    struct inode *ind = iget_locked(sb, ino);
    ind->private = node;
    ind->imode = node->imode;
    ind->size = node->size;
    ind->nlinks = node->nlinks;
    if (node->imode & IMODE_DIR)
        ind->fops = &ext2_dirfile_ops;
    else if (node->imode & IMODE_FIFO)
        ind->fops = &ext2_fifo_ops;
    else
        ind->fops = &ext2_regfile_ops;
    ind->iops = &ext2_inode_ops;
    return ind;
}

void ext2_vfs_init(void) {
    infof("ext2 vfs init");

    if (ext2_init() < 0)
        panic("ext2 init failed");

    ext2_sb.name = "ext2";
    ext2_sb.ops = &ext2_sb_ops;
    ext2_sb.private = &ext2_info;
    ext2_sb.list = NULL;
    spinlock_init(&ext2_sb.lock, "ext2 sb list lock");

    struct inode *root = ext2_iget(&ext2_sb, 0);
    if (root == NULL)
        panic("ext2: failed to load root inode");
    iunlock(root);
    ext2_sb.root = root;

    assert(rootfs == NULL);
    rootfs = &ext2_sb;
}
