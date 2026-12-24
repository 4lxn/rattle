// Copyright 2026 Caio Figueirôa
// SPDX-License-Identifier: Apache-2.0

// Starts a program with `posix_spawnp`. That function takes lists of pointers, and a contract of an import would
// have to own all that they lead to. This one takes the words as one text, with a byte 0 at the end of each.

#define _GNU_SOURCE
#include <errno.h>
#include <signal.h>
#include <spawn.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

// Gives 0, or the number of an error. The child leads a group of its own, blocks no signal and doesn't ignore SIGPIPE.
int start_program(const char *words, size_t size, pid_t *child) {
    size_t count = 0;
    for (size_t i = 0; i < size; i++) count += words[i] == 0;
    if (count == 0 || words[size - 1] != 0) return EINVAL;
    const char **list = calloc(count + 1, sizeof *list);
    if (!list) return ENOMEM;
    for (size_t i = 0; i < count; i++, words += strlen(words) + 1) list[i] = words;

    signal(SIGCHLD, SIG_DFL);  // If it were ignored, Linux would give the child's number away without a wait.
    sigset_t none, usual;
    sigemptyset(&none);
    sigemptyset(&usual);
    sigaddset(&usual, SIGPIPE);
    posix_spawnattr_t how;
    int error = posix_spawnattr_init(&how);
    if (!error) {
        posix_spawnattr_setflags(&how, POSIX_SPAWN_SETPGROUP | POSIX_SPAWN_SETSIGDEF | POSIX_SPAWN_SETSIGMASK);
        posix_spawnattr_setsigdefault(&how, &usual);
        posix_spawnattr_setsigmask(&how, &none);
        error = posix_spawnp(child, list[0], NULL, &how, (char **)list, environ);
        posix_spawnattr_destroy(&how);
    }
    free(list);
    return error;
}
