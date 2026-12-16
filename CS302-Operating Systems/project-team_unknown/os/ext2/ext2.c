#include "defs.h"
#include "ext2.h"

struct ext2_fs_info ext2_info;

struct ext2_superblock_state {
    struct ext2_node *root;
    uint32 used_ino;
    spinlock_t lock;
};

static struct ext2_superblock_state ext2_sb_state;
static allocator_t allocator_ext2node;
static allocator_t allocator_ext2page;
static allocator_t allocator_ext2dirent;
static allocator_t allocator_ext2fifo;

static int ext2_fifo_read(struct file *file, void *__either buf, loff_t len);
static int ext2_fifo_write(struct file *file, void *__either buf, loff_t len);
static int ext2_fifo_close(struct file *file);

struct file_operations ext2_fifo_ops = {
    .read = ext2_fifo_read,
    .write = ext2_fifo_write,
    .close = ext2_fifo_close,
};

struct ext2_node *ext2_nodes_find(uint32 ino) {
    acquire(&ext2_sb_state.lock);
    struct ext2_node *cur = ext2_sb_state.root;
    while (cur != NULL) {
        if (cur->ino == ino) {
            release(&ext2_sb_state.lock);
            return cur;
        }
        cur = cur->next;
    }
    release(&ext2_sb_state.lock);
    return NULL;
}

static uint32 ext2_next_ino(void) {
    acquire(&ext2_sb_state.lock);
    uint32 ino = ext2_sb_state.used_ino++;
    release(&ext2_sb_state.lock);
    return ino;
}

void ext2_read_bytes(uint64 byte_off, void *dst, uint64 len) {
    (void)byte_off;
    memset(dst, 0, len);
}

int ext2_init(void) {
    if (ext2_info.groups != NULL)
        return 0;

    memset(&ext2_info, 0, sizeof(ext2_info));
    ext2_info.block_size = BSIZE;
    ext2_info.inode_size = 128;
    ext2_info.groups_count = 1;
    ext2_info.inodes_per_group = 1024;
    ext2_info.groups = (struct ext2_group_desc *)PA_TO_KVA(kallocpage());
    if (ext2_info.groups == NULL)
        return -ENOMEM;
    memset(ext2_info.groups, 0, BSIZE);

    allocator_init(&allocator_ext2node, "ext2node", sizeof(struct ext2_node), 2048);
    allocator_init(&allocator_ext2page, "ext2page", sizeof(struct ext2_page), 20000);
    allocator_init(&allocator_ext2dirent, "ext2dirent", sizeof(struct ext2_dirent_node), 4096);
    allocator_init(&allocator_ext2fifo, "ext2fifo", sizeof(struct ext2_fifo), 64);
    ext2_sb_state.root = NULL;
    ext2_sb_state.used_ino = 1;
    spinlock_init(&ext2_sb_state.lock, "ext2lock");

    struct ext2_node *root = kalloc(&allocator_ext2node);
    memset(root, 0, sizeof(*root));
    root->ino = 0;
    root->imode = IMODE_DIR;
    root->nlinks = 2;
    root->size = 0;
    // create initial page node for root (even though root is a dir, keep filedata NULL)
    root->u.filedata = NULL;

    struct ext2_node *hello = kalloc(&allocator_ext2node);
    memset(hello, 0, sizeof(*hello));
    hello->ino = ext2_next_ino();
    hello->imode = IMODE_REG;
    hello->nlinks = 1;
    hello->size = 0;
    // allocate first data page node for hello
    {
        struct ext2_page *pnode = kalloc(&allocator_ext2page);
        memset(pnode, 0, sizeof(*pnode));
        void *__pa pg = kallocpage();
        if (pg == NULL)
            return -ENOMEM;
        pnode->idx = 0;
        pnode->page = (void *)PA_TO_KVA(pg);
        memset(pnode->page, 0, PGSIZE);
        pnode->next = NULL;
        hello->u.filedata = (void *)pnode;
    }

    struct ext2_dirent_node *de = kalloc(&allocator_ext2dirent);
    memset(de, 0, sizeof(*de));
    de->ino = hello->ino;
    strncpy(de->name, "hello", DIRSIZ);
    de->next = NULL;
    root->u.dirs = de;
    root->size = sizeof(struct dirent);

    root->next = hello;
    hello->next = NULL;
    ext2_sb_state.root = root;
    return 0;
}

static struct ext2_node *ext2_node_create(imode_t mode) {
    struct ext2_node *node = kalloc(&allocator_ext2node);
    memset(node, 0, sizeof(*node));
    node->ino = ext2_next_ino();
    node->imode = mode;
    node->nlinks = 1;
    node->size = 0;
    // For regular files, create initial page node for page index 0.
    // For directories, leave u.filedata (dirs) NULL so dir entries can be stored there.
    if (mode & IMODE_REG) {
        struct ext2_page *pnode = kalloc(&allocator_ext2page);
        memset(pnode, 0, sizeof(*pnode));
        void *__pa pg = kallocpage();
        if (pg == NULL)
            panic("ext2: kallocpage failed in node_create");
        pnode->idx = 0;
        pnode->page = (void *)PA_TO_KVA(pg);
        memset(pnode->page, 0, PGSIZE);
        pnode->next = NULL;
        node->u.filedata = (void *)pnode;
    } else if (mode & IMODE_FIFO) {
        struct ext2_fifo *fifo = kalloc(&allocator_ext2fifo);
        memset(fifo, 0, sizeof(*fifo));
        spinlock_init(&fifo->lock, "ext2fifo");
        node->u.fifo = fifo;
    } else {
        node->u.filedata = NULL;
    }
    return node;
}

static struct ext2_dirent_node *ext2_dirent_find(struct ext2_node *dir, const char *name, struct ext2_dirent_node **prev_out) {
    struct ext2_dirent_node *prev = NULL;
    struct ext2_dirent_node *cur = dir->u.dirs;
    while (cur != NULL) {
        debugf("ext2_dirent_find: cur=%p name=%s searching=%s\n", cur, cur->name, name);
        if (strncmp(cur->name, name, DIRSIZ) == 0) {
            if (prev_out)
                *prev_out = prev;
            return cur;
        }
        prev = cur;
        cur = cur->next;
    }
    if (prev_out)
        *prev_out = prev;
    return NULL;
}

static int ext2_dirent_append(struct ext2_node *dir, const char *name, uint32 ino) {
    if (ext2_dirent_find(dir, name, NULL) != NULL)
        return -EEXIST;

    struct ext2_dirent_node *de = kalloc(&allocator_ext2dirent);
    memset(de, 0, sizeof(*de));
    de->ino = ino;
    strncpy(de->name, name, DIRSIZ - 1);
    de->next = NULL;

    if (dir->u.dirs == NULL) {
        dir->u.dirs = de;
    } else {
        struct ext2_dirent_node *tail = dir->u.dirs;
        while (tail->next != NULL)
            tail = tail->next;
        tail->next = de;
    }
    dir->size += sizeof(struct dirent);
    return 0;
}

static int ext2_dirent_remove(struct ext2_node *dir, const char *name, uint32 *ino_out) {
    struct ext2_dirent_node *prev = NULL;
    struct ext2_dirent_node *de = ext2_dirent_find(dir, name, &prev);
    if (de == NULL)
        return -ENOENT;

    debugf("ext2_dirent_remove: removing %s at %p prev=%p\n", name, de, prev);

    if (ino_out)
        *ino_out = de->ino;

    if (prev == NULL)
        dir->u.dirs = de->next;
    else
        prev->next = de->next;

    kfree(&allocator_ext2dirent, de);
    if (dir->size >= sizeof(struct dirent))
        dir->size -= sizeof(struct dirent);
    return 0;
}

static int ext2_dir_is_empty(struct ext2_node *dir) {
    for (struct ext2_dirent_node *de = dir->u.dirs; de != NULL; de = de->next) {
        if (strncmp(de->name, ".", DIRSIZ) == 0)
            continue;
        if (strncmp(de->name, "..", DIRSIZ) == 0)
            continue;
        return 0;
    }
    return 1;
}

static struct ext2_node *ext2_inode_to_node(struct inode *ind) {
    return ind->private;
}

static struct ext2_page *ext2_find_page(struct ext2_node *node, int page_idx) {
    struct ext2_page *p = (struct ext2_page *)node->u.filedata;
    while (p) {
        if ((int)p->idx == page_idx)
            return p;
        p = p->next;
    }
    return NULL;
}

static int ext2_read_data(struct ext2_node *node, loff_t pos, void *__either buf, loff_t len) {
    if (pos >= node->size)
        return 0;
    loff_t rlen = MIN(len, node->size - pos);
    loff_t orig_rlen = rlen;

    char zbuf[PGSIZE];
    memset(zbuf, 0, sizeof(zbuf));

    while (rlen > 0) {
        int page_idx = pos / PGSIZE;
        int offset = pos % PGSIZE;
        int avail = MIN((int)rlen, PGSIZE - offset);

        struct ext2_page *p = ext2_find_page(node, page_idx);
        void *page = p ? p->page : NULL;

        int ret;
        if (page != NULL) {
            ret = vfs_either_copy_out(buf, (char *)page + offset, avail);
        } else {
            ret = vfs_either_copy_out(buf, zbuf + offset, avail);
        }

        if (ret <= 0)
            return ret;

        buf = (char *)buf + ret;
        pos += ret;
        rlen -= ret;
    }
    return (int)orig_rlen;
}

static int ext2_write_data(struct ext2_node *node, loff_t pos, void *__either buf, loff_t len) {
    loff_t wlen = len;
    loff_t orig_wlen = wlen;

    while (wlen > 0) {
        int page_idx = pos / PGSIZE;
        int offset = pos % PGSIZE;
        int avail = MIN((int)wlen, PGSIZE - offset);

        struct ext2_page *p = ext2_find_page(node, page_idx);
        if (p == NULL) {
            // allocate new page node and page
            p = kalloc(&allocator_ext2page);
            if (p == NULL) {
                debugf("ext2_write_data: failed to kalloc page node for ino=%d\n", node->ino);
                return -ENOMEM;
            }
            memset(p, 0, sizeof(*p));
            void *__pa pg = kallocpage();
            if (pg == NULL) {
                debugf("ext2_write_data: kallocpage failed for ino=%d page_idx=%d\n", node->ino, page_idx);
                kfree(&allocator_ext2page, p);
                return -ENOMEM;
            }
            p->idx = page_idx;
            p->page = (void *)PA_TO_KVA(pg);
            memset(p->page, 0, PGSIZE);
            // insert at head
            p->next = (struct ext2_page *)node->u.filedata;
            node->u.filedata = (void *)p;
        }

        void *page = p->page;
        int ret = vfs_either_copy_in(buf, (char *)page + offset, avail);
        if (ret <= 0)
            return ret;

        buf = (char *)buf + ret;
        pos += ret;
        wlen -= ret;
        if (node->size < pos)
            node->size = pos;
    }
    return (int)orig_wlen;
}

#define EXT2_FIFO_OPEN_READ  0x1
#define EXT2_FIFO_OPEN_WRITE 0x2

static void ext2_fifo_mark_open(struct file *file, struct ext2_fifo *fifo, int mode_flags) {
    if ((mode_flags & EXT2_FIFO_OPEN_READ) && !(file->pos & EXT2_FIFO_OPEN_READ)) {
        fifo->readers++;
        file->pos |= EXT2_FIFO_OPEN_READ;
        wakeup(&fifo->readers);
    }
    if ((mode_flags & EXT2_FIFO_OPEN_WRITE) && !(file->pos & EXT2_FIFO_OPEN_WRITE)) {
        fifo->writers++;
        file->pos |= EXT2_FIFO_OPEN_WRITE;
        wakeup(&fifo->writers);
    }
}

static int ext2_fifo_read(struct file *file, void *__either buf, loff_t len) {
    struct inode *inode = file_inode(file);
    struct ext2_node *node = ext2_inode_to_node(inode);
    if (node == NULL || !(node->imode & IMODE_FIFO) || node->u.fifo == NULL)
        return -EINVAL;

    struct ext2_fifo *fifo = node->u.fifo;
    struct proc *pr = curr_proc();
    int i = 0;

    acquire(&fifo->lock);
    ext2_fifo_mark_open(file, fifo, EXT2_FIFO_OPEN_READ);

    while (fifo->nread == fifo->nwrite) {
        if (fifo->writers == 0) {
            if (iskilled(pr)) {
                release(&fifo->lock);
                return -1;
            }
            sleep(&fifo->writers, &fifo->lock);
            continue;
        }
        if (iskilled(pr)) {
            release(&fifo->lock);
            return -1;
        }
        sleep(&fifo->nread, &fifo->lock);
    }

    for (i = 0; i < (int)len; i++) {
        if (fifo->nread == fifo->nwrite)
            break;
        char ch = fifo->data[fifo->nread++ % EXT2_FIFO_SIZE];
        int ret = vfs_either_copy_out(buf, &ch, 1);
        if (ret <= 0)
            break;
        buf = (char *)buf + ret;
    }

    wakeup(&fifo->nwrite);
    release(&fifo->lock);
    return i;
}

static int ext2_fifo_write(struct file *file, void *__either buf, loff_t len) {
    struct inode *inode = file_inode(file);
    struct ext2_node *node = ext2_inode_to_node(inode);
    if (node == NULL || !(node->imode & IMODE_FIFO) || node->u.fifo == NULL)
        return -EINVAL;

    struct ext2_fifo *fifo = node->u.fifo;
    struct proc *pr = curr_proc();
    int i = 0;

    acquire(&fifo->lock);
    ext2_fifo_mark_open(file, fifo, EXT2_FIFO_OPEN_WRITE);

    while (i < (int)len) {
        while (fifo->readers == 0) {
            if (iskilled(pr)) {
                release(&fifo->lock);
                return -1;
            }
            sleep(&fifo->readers, &fifo->lock);
        }
        if (fifo->nwrite == fifo->nread + EXT2_FIFO_SIZE) {
            wakeup(&fifo->nread);
            sleep(&fifo->nwrite, &fifo->lock);
            continue;
        }
        char ch;
        int ret = vfs_either_copy_in(buf, &ch, 1);
        if (ret <= 0)
            break;
        fifo->data[fifo->nwrite++ % EXT2_FIFO_SIZE] = ch;
        buf = (char *)buf + ret;
        i++;
    }

    wakeup(&fifo->nread);
    release(&fifo->lock);
    return i;
}

static int ext2_fifo_close(struct file *file) {
    struct inode *inode = file_inode(file);
    struct ext2_node *node = inode ? ext2_inode_to_node(inode) : NULL;
    struct ext2_fifo *fifo = node ? node->u.fifo : NULL;

    if (fifo != NULL) {
        acquire(&fifo->lock);
        if (file->pos & EXT2_FIFO_OPEN_READ) {
            if (fifo->readers > 0)
                fifo->readers--;
            wakeup(&fifo->readers);
            wakeup(&fifo->nwrite);
        }
        if (file->pos & EXT2_FIFO_OPEN_WRITE) {
            if (fifo->writers > 0)
                fifo->writers--;
            wakeup(&fifo->writers);
            wakeup(&fifo->nread);
        }
        file->pos = 0;
        release(&fifo->lock);
    }

    return generic_file_close(file);
}

int ext2_read(struct file *file, void *__either buf, loff_t len) {
    struct ext2_node *node = ext2_inode_to_node(file_inode(file));
    if (node == NULL || !(node->imode & IMODE_REG))
        return -EINVAL;
    int ret = ext2_read_data(node, file->pos, buf, len);
    if (ret > 0)
        file->pos += ret;
    return ret;
}

int ext2_write(struct file *file, void *__either buf, loff_t len) {
    struct ext2_node *node = ext2_inode_to_node(file_inode(file));
    if (node == NULL || !(node->imode & IMODE_REG))
        return -EINVAL;
    int ret = ext2_write_data(node, file->pos, buf, len);
    if (ret > 0)
        file->pos += ret;
    if (ret >= 0) {
        struct inode *inode = file_inode(file);
        inode->size = node->size;
    }
    return ret;
}

int ext2_iterate(struct file *file, void *__either buf, loff_t len) {
    struct inode *inode = file_inode(file);
    struct ext2_node *node = ext2_inode_to_node(inode);
    if (node == NULL || !(node->imode & IMODE_DIR))
        return -EINVAL;

    char kbuf[PGSIZE];
    struct dirent *dents = (struct dirent *)kbuf;
    ilock(inode);
    int idx = file->pos / sizeof(struct dirent);
    int count = 0;

    int i = 0;
    for (struct ext2_dirent_node *de = node->u.dirs; de != NULL && count < (int)(sizeof(kbuf) / sizeof(struct dirent)); de = de->next, i++) {
        if (i < idx)
            continue;
        dents[count].ino = de->ino;
        memset(dents[count].name, 0, sizeof(dents[count].name));
        strncpy(dents[count].name, de->name, sizeof(dents[count].name) - 1);
        count++;
    }
    iunlock(inode);

    if (count == 0)
        return 0;

    int total = count * sizeof(struct dirent);
    if (total > len)
        total = len - (len % sizeof(struct dirent));
    if (total <= 0)
        return 0;

    int ret = vfs_either_copy_out(buf, kbuf, total);
    if (ret > 0)
        file->pos += ret;
    return ret;
}

int ext2_lookup(struct inode *parent, struct dentry *dentry) {
    struct ext2_node *dir = ext2_inode_to_node(parent);
    if (dir == NULL || !(dir->imode & IMODE_DIR))
        return -ENOTDIR;

    if (strncmp(dentry->name, ".", DIRSIZ) == 0) {
        dentry->ind = parent;
        iget(parent);
        debugf("ext2_lookup: dot entry parent_ino=%d\n", parent->ino);
        return 0;
    }

    struct ext2_dirent_node *de = ext2_dirent_find(dir, dentry->name, NULL);
    if (de == NULL)
        return -ENOENT;

    debugf("ext2_lookup: parent_ino=%d name=%s found_ino=%d\n", parent->ino, dentry->name, de->ino);

    // If the directory entry points to the parent inode ("..") or the same inode,
    // avoid calling ext2_iget which would attempt to acquire the inode sleeplock
    // again (leading to a deadlock/assert). Instead, return the existing locked
    // parent inode and bump its refcount.
    if (de->ino == parent->ino) {
        debugf("ext2_lookup: same inode, avoiding double-lock for ino=%d\n", parent->ino);
        dentry->ind = parent;
        iget(parent); // increment ref; parent is already locked by caller
        return 0;
    }

    debugf("ext2_lookup: calling ext2_iget for ino=%d\n", de->ino);
    dentry->ind = ext2_iget(parent->sb, de->ino);
    if (dentry->ind == NULL)
        return -ENOENT;
    return 0;
}

int ext2_create(struct inode *parent, struct dentry *dentry) {
    struct ext2_node *dir = ext2_inode_to_node(parent);
    if (dir == NULL || !(dir->imode & IMODE_DIR))
        return -ENOTDIR;
    if (ext2_dirent_find(dir, dentry->name, NULL) != NULL)
        return -EEXIST;

    struct ext2_node *child = ext2_node_create(IMODE_REG);
    child->nlinks = 1;
    child->size = 0;
    ext2_dirent_append(dir, dentry->name, child->ino);
    child->next = ext2_sb_state.root->next;
    ext2_sb_state.root->next = child;
    dentry->ind = ext2_iget(parent->sb, child->ino);
    return 0;
}

int ext2_unlink(struct inode *parent, struct dentry *dentry) {
    struct ext2_node *dir = ext2_inode_to_node(parent);
    if (dir == NULL || !(dir->imode & IMODE_DIR))
        return -ENOTDIR;

    uint32 ino = 0;
    int ret = ext2_dirent_remove(dir, dentry->name, &ino);
    if (ret < 0)
        return ret;

    struct inode *ind = ext2_iget(parent->sb, ino);
    if (ind != NULL) {
        struct ext2_node *node = ext2_inode_to_node(ind);
        if (node != NULL && node->nlinks > 0)
            node->nlinks--;
        ind->nlinks = node ? node->nlinks : 0;
        iunlockput(ind);
    }
    return 0;
}

int ext2_mkdir(struct inode *parent, struct dentry *dentry) {
    struct ext2_node *dir = ext2_inode_to_node(parent);
    if (dir == NULL || !(dir->imode & IMODE_DIR))
        return -ENOTDIR;
    if (ext2_dirent_find(dir, dentry->name, NULL) != NULL)
        return -EEXIST;

    struct ext2_node *child = ext2_node_create(IMODE_DIR);
    child->nlinks = 2;
    ext2_dirent_append(child, ".", child->ino);
    ext2_dirent_append(child, "..", dir->ino);
    ext2_dirent_append(dir, dentry->name, child->ino);
    dir->nlinks++;
    parent->nlinks = dir->nlinks;
    child->next = ext2_sb_state.root->next;
    ext2_sb_state.root->next = child;
    dentry->ind = ext2_iget(parent->sb, child->ino);
    return 0;
}

int ext2_rmdir(struct inode *parent, struct dentry *dentry) {
    struct ext2_node *dir = ext2_inode_to_node(parent);
    if (dir == NULL || !(dir->imode & IMODE_DIR))
        return -ENOTDIR;

    if (strncmp(dentry->name, ".", DIRSIZ) == 0 || strncmp(dentry->name, "..", DIRSIZ) == 0)
        return -EINVAL;

    struct ext2_dirent_node *de = ext2_dirent_find(dir, dentry->name, NULL);
    if (de == NULL)
        return -ENOENT;

    struct inode *ind = ext2_iget(parent->sb, de->ino);
    if (ind == NULL)
        return -ENOENT;
    struct ext2_node *node = ext2_inode_to_node(ind);
    if (node == NULL || !(node->imode & IMODE_DIR)) {
        iunlockput(ind);
        return -ENOTDIR;
    }
    if (!ext2_dir_is_empty(node)) {
        iunlockput(ind);
        return -ENOTEMPTY;
    }

    uint32 ino = 0;
    int ret = ext2_dirent_remove(dir, dentry->name, &ino);
    if (ret < 0)
        return ret;

    if (dir->nlinks > 0)
        dir->nlinks--;
    parent->nlinks = dir->nlinks;
    node->nlinks = 0;
    ind->nlinks = 0;
    iunlockput(ind);
    return 0;
}

int ext2_mkfifo(struct inode *parent, struct dentry *dentry) {
    struct ext2_node *dir = ext2_inode_to_node(parent);
    if (dir == NULL || !(dir->imode & IMODE_DIR))
        return -ENOTDIR;
    if (ext2_dirent_find(dir, dentry->name, NULL) != NULL)
        return -EEXIST;

    struct ext2_node *child = ext2_node_create(IMODE_FIFO);
    child->nlinks = 1;
    child->size = 0;
    ext2_dirent_append(dir, dentry->name, child->ino);
    child->next = ext2_sb_state.root->next;
    ext2_sb_state.root->next = child;
    dentry->ind = ext2_iget(parent->sb, child->ino);
    return 0;
}

void ext2_write_inode(struct inode *inode) {
    struct ext2_node *node = ext2_inode_to_node(inode);
    if (node == NULL)
        return;

    node->size = inode->size;
    node->nlinks = inode->nlinks;
}
