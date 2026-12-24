"""Restrict this Linux child and all descendants to local files. Fail closed."""

import ctypes as c, errno, os, sys, socket

lib = c.CDLL("libseccomp.so.2")
lib.seccomp_init.restype = c.c_void_p
ctx = c.c_void_p(lib.seccomp_init(0x7FFF0000))
if not ctx:
    raise RuntimeError("no filter")
for name in ("socket", "connect", "sendto", "sendmsg", "sendmmsg", "io_uring_setup"):
    call = lib.seccomp_syscall_resolve_name(name.encode())
    if call < 0 or lib.seccomp_rule_add(ctx, 0x50000 | errno.EPERM, call, 0):
        raise RuntimeError(name)
if lib.seccomp_load(ctx):
    raise RuntimeError("network restriction unavailable")
try:
    socket.socket()
except PermissionError:
    pass
else:
    raise RuntimeError("refusing network access")
os.execv(sys.executable, [sys.executable, *sys.argv[1:]])
