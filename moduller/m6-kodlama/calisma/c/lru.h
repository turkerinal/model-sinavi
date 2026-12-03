#ifndef LRU_H
#define LRU_H

#include <stddef.h>

/* A least-recently-used cache from strings to strings. See the task description. */
typedef struct lru lru;

lru *lru_new(size_t capacity);
void lru_free(lru *c);
int lru_put(lru *c, const char *key, const char *value);
const char *lru_get(lru *c, const char *key);
int lru_remove(lru *c, const char *key);
size_t lru_size(const lru *c);
size_t lru_keys(const lru *c, const char **out, size_t max);

#endif
