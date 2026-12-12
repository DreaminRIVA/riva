#ifndef RIVA_COMPAT_IO_H
#define RIVA_COMPAT_IO_H

#ifdef _WIN32
#include_next <io.h>
#else
#include <unistd.h>
#include <fcntl.h>
#include <sys/stat.h>

#ifndef O_BINARY
#define O_BINARY 0
#endif
#ifndef _O_BINARY
#define _O_BINARY 0
#define _O_RDONLY O_RDONLY
#define _O_WRONLY O_WRONLY
#define _O_RDWR   O_RDWR
#define _O_CREAT  O_CREAT
#define _O_TRUNC  O_TRUNC
#define _O_APPEND O_APPEND
#define _S_IREAD  0400
#define _S_IWRITE 0200
#endif

#ifdef __cplusplus
extern "C" {
#endif
long filelength(int fd);
#ifdef __cplusplus
}
#endif

#endif /* !_WIN32 */

#endif /* RIVA_COMPAT_IO_H */
