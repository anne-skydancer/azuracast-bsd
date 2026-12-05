/* Native, unprivileged exec boundary: no resident process and no privilege delegation. */
#include <sys/types.h>
#include <unistd.h>
#include <string.h>
#include <stdio.h>
#include <sysexits.h>

int
main(int argc, char **argv)
{
    if (getuid() == 0 || geteuid() != getuid() || getegid() != getgid()) {
        fputs("Native application services require an unprivileged identity.\n", stderr);
        return EX_NOPERM;
    }
    if (argc < 3 || strcmp(argv[1], "/usr/sbin/daemon") != 0) {
        fputs("Only the registered native daemon launch is supported.\n", stderr);
        return EX_USAGE;
    }
    /* PHP streams, request sockets and lifecycle locks must not cross this boundary. */
    closefrom(STDERR_FILENO + 1);
    execv("/usr/sbin/daemon", argv + 1);
    fputs("Cannot execute native daemon.\n", stderr);
    return EX_OSERR;
}
