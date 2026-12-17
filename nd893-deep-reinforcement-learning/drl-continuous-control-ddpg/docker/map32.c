/* LD_PRELOAD shim for running Unity 2017 (Mono) under qemu-user.
 * qemu-user ignores MAP_32BIT, but Mono's amd64 JIT needs its code memory within
 * a 32-bit displacement of the binary. Requests with MAP_32BIT are therefore
 * placed at the first free address above 1 GiB and below 2 GiB. */
#define _GNU_SOURCE
#include <dlfcn.h>
#include <errno.h>
#include <stdint.h>
#include <sys/mman.h>

#ifndef MAP_FIXED_NOREPLACE
#define MAP_FIXED_NOREPLACE 0x100000
#endif

static void *(*real_mmap)(void *, size_t, int, int, int, off_t);
static uintptr_t next_hint = 0x40000000UL;

void *mmap(void *addr, size_t len, int prot, int flags, int fd, off_t off) {
    if (!real_mmap) real_mmap = dlsym(RTLD_NEXT, "mmap");
    if (!(flags & MAP_32BIT)) return real_mmap(addr, len, prot, flags, fd, off);
    flags &= ~MAP_32BIT;
    size_t step = (len + 0xffffUL) & ~0xffffUL;
    while (next_hint + step < 0x7fff0000UL) {
        void *p = real_mmap((void *)next_hint, len, prot, flags | MAP_FIXED_NOREPLACE, fd, off);
        if (p != MAP_FAILED) { next_hint += step; return p; }
        next_hint += 0x100000UL;
    }
    errno = ENOMEM;
    return MAP_FAILED;
}
void *mmap64(void *addr, size_t len, int prot, int flags, int fd, off_t off) {
    return mmap(addr, len, prot, flags, fd, off);
}
