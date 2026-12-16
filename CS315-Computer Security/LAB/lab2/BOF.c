#include <stdlib.h>
#include <stdio.h>
#include <string.h>


int bufferOverflow(const char * str)
{
    int array[12];
    volatile long a = 0xdeadbeef;
    char buffer[26];
    int b = str[5];
    b++;
    array[1] = b;
    /* This line has a buffer overflow vulnerability. */
    strcpy(buffer, str);
    return a;
}

int main(int argc, char ** argv)
{
    char aString[512];
    FILE *badfile;

    printf("Buffer overflow vulnerability starting up...\n");
    badfile = fopen("badfile", "r");
    fread(aString, sizeof(char), 512, badfile);

    bufferOverflow(aString);

    printf("bufferOverflow() function returned\n");

    return 1;
}