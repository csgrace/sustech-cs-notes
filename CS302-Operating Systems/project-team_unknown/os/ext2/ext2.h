#ifndef EXT2_H
#define EXT2_H

#include "../fs/fs.h"

#define EXT2_MAGIC 0xEF53
#define EXT2_ROOT_INO 2

#define EXT2_S_IFSOCK 0xC000
#define EXT2_S_IFLNK  0xA000
#define EXT2_S_IFREG  0x8000
#define EXT2_S_IFBLK  0x6000
#define EXT2_S_IFDIR  0x4000
#define EXT2_S_IFCHR  0x2000
#define EXT2_S_IFIFO  0x1000

#define EXT2_NDIR_BLOCKS 12

struct ext2_superblock {
    uint32 s_inodes_count;
    uint32 s_blocks_count;
    uint32 s_r_blocks_count;
    uint32 s_free_blocks_count;
    uint32 s_free_inodes_count;
    uint32 s_first_data_block;
    uint32 s_log_block_size;
    uint32 s_log_frag_size;
    uint32 s_blocks_per_group;
    uint32 s_frags_per_group;
    uint32 s_inodes_per_group;
    uint32 s_mtime;
    uint32 s_wtime;
    uint16 s_mnt_count;
    uint16 s_max_mnt_count;
    uint16 s_magic;
    uint16 s_state;
    uint16 s_errors;
    uint16 s_minor_rev_level;
    uint32 s_lastcheck;
    uint32 s_checkinterval;
    uint32 s_creator_os;
    uint32 s_rev_level;
    uint16 s_def_resuid;
    uint16 s_def_resgid;
    uint32 s_first_ino;
    uint16 s_inode_size;
    uint16 s_block_group_nr;
} __attribute__((packed));

struct ext2_group_desc {
    uint32 bg_block_bitmap;
    uint32 bg_inode_bitmap;
    uint32 bg_inode_table;
    uint16 bg_free_blocks_count;
    uint16 bg_free_inodes_count;
    uint16 bg_used_dirs_count;
    uint16 bg_pad;
    uint32 bg_reserved[3];
} __attribute__((packed));
static_assert(sizeof(struct ext2_group_desc) == 32);

struct ext2_inode {
    uint16 i_mode;
    uint16 i_uid;
    uint32 i_size;
    uint32 i_atime;
    uint32 i_ctime;
    uint32 i_mtime;
    uint32 i_dtime;
    uint16 i_gid;
    uint16 i_links_count;
    uint32 i_blocks;
    uint32 i_flags;
    uint32 i_osd1;
    uint32 i_block[15];
    uint32 i_generation;
    uint32 i_file_acl;
    uint32 i_dir_acl;
    uint32 i_faddr;
    uint8 i_osd2[12];
} __attribute__((packed));
static_assert(sizeof(struct ext2_inode) == 128);

struct ext2_dir_entry_2 {
    uint32 inode;
    uint16 rec_len;
    uint8 name_len;
    uint8 file_type;
    char name[];
} __attribute__((packed));

struct ext2_fs_info {
    struct ext2_superblock sb;
    struct ext2_group_desc *groups;
    uint32 block_size;
    uint32 groups_count;
    uint32 inode_size;
    uint32 inodes_per_group;
};

struct ext2_dirent_node {
    uint32 ino;
    char name[DIRSIZ];
    struct ext2_dirent_node *next;
};

struct ext2_page {
    uint32 idx;
    void *page; // KVA of page data
    struct ext2_page *next;
};

#define EXT2_FIFO_SIZE 512

struct ext2_fifo {
    struct spinlock lock;
    char data[EXT2_FIFO_SIZE];
    uint nread;
    uint nwrite;
    int readers;
    int writers;
};

struct ext2_node {
    uint32 ino;
    imode_t imode;
    loff_t size;
    uint16 nlinks;
    struct ext2_node *next;
    union {
        void *filedata; // when used for regular files, points to head of ext2_page list
        struct ext2_dirent_node *dirs;
        struct ext2_fifo *fifo;
    } u;
};

extern struct ext2_fs_info ext2_info;
struct ext2_node *ext2_nodes_find(uint32 ino);

int ext2_init(void);
void ext2_vfs_init(void);
struct inode *ext2_iget(struct superblock *sb, uint32 ino);
void ext2_read_bytes(uint64 byte_off, void *dst, uint64 len);

int ext2_read(struct file *file, void *__either buf, loff_t len);
int ext2_write(struct file *file, void *__either buf, loff_t len);
int ext2_iterate(struct file *file, void *__either buf, loff_t len);
int ext2_lookup(struct inode *parent, struct dentry *dentry);
int ext2_create(struct inode *parent, struct dentry *dentry);
int ext2_unlink(struct inode *parent, struct dentry *dentry);
int ext2_mkdir(struct inode *parent, struct dentry *dentry);
int ext2_rmdir(struct inode *parent, struct dentry *dentry);
int ext2_mkfifo(struct inode *parent, struct dentry *dentry);
void ext2_write_inode(struct inode *inode);

#endif  // EXT2_H
