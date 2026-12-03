Coding task. The current directory has three subdirectories, `python/`, `c/` and `js/`, each with a stub to complete. Implement all three to the specifications below. Hidden tests will check every rule, including the edge cases. Do not ask questions; work alone until you are done. You may write and run your own tests, but delete every helper file you create, and do not add any other files. Use only the standard library of each language. When you finish, reply with a short summary.

Tools: `python3` (3.14), `gcc`, `node` (ES modules).

## 1. `python/tmpl.py`: a small template language

Implement `render(template: str, context: dict) -> str` and the exception class `TemplateError(Exception)` (already declared).

**Output tags**
- `{{ expr }}` writes the value of `expr`, HTML-escaped: `&` → `&amp;`, `<` → `&lt;`, `>` → `&gt;`, `"` → `&quot;`, `'` → `&#39;`.
- `{{{ expr }}}` writes the value without escaping.
- Spaces next to the delimiters are optional: `{{x}}` and `{{  x  }}` are the same.

**Expressions**
- An expression is a path `name` or `name.part.part`. Each part looks up a dict key; on a list or tuple, a part made of digits is an index (`items.0`). If any step is missing (missing key, index out of range, or a lookup on a value that is neither a dict nor a list), the value is *missing*.
- An expression may be followed by filters: `expr | filter | filter:arg`. Filters apply from left to right. An argument is an integer (`-3`, `12`) or a double-quoted string in which `\"` and `\\` are the only escapes.

**Converting a value to text**
- missing and `None` → empty text; `True`/`False` → `true`/`false`;
- a `float` with an integral value → without a decimal part (`3.0` → `3`); any other `float` → `str(value)`;
- a list or tuple → its items, each converted by these same rules, joined with `, `;
- anything else → `str(value)`.

**Filters** (an unknown filter name is an error)
- `upper`, `lower`: convert the value to text first, then change case. `trim`: convert to text, then strip whitespace at both ends.
- `length`: `len(value)`; a missing value has length 0.
- `default:"text"`: replaces the value with the argument when it is missing, `None` or `""`, and never otherwise (`0` and `False` are kept).
- `fixed:N`: the number formatted with `N` decimals, exactly like Python's `format(value, f".{N}f")`.
- `join:"sep"`: joins the items of a list, each converted to text by the rules above, with `sep`.
- `truncate:N`: converts to text; if the text is longer than `N` characters, keeps its first `N - 1` characters followed by `…` (one character, U+2026).

**Blocks**
- `{% if expr %}…{% elif expr %}…{% else %}…{% endif %}`: `elif` and `else` are optional and there may be several `elif`s. Writing `not expr` negates. False values: missing, `None`, `False`, `0`, `0.0`, `""`, and empty lists, tuples and dicts; everything else is true. Filters are allowed in conditions (`{% if items | length %}`).
- `{% for x in expr %}…{% else %}…{% endfor %}`: repeats the body for each item; the optional `else` part is written when there are no items (missing counts as no items). In the body, `x` and `loop` are visible: `loop.index` (starting at 1), `loop.first`, `loop.last`. A nested loop has its own `loop`. The loop variable hides an outer name of the same name only inside the loop; after `endfor` the outer value is visible again.
- `{% raw %}…{% endraw %}`: the content is written exactly as it is, tags included.
- `{# comment #}`: writes nothing.

**Whitespace control**: a `-` right after an opening delimiter (`{{-`, `{%-`, `{#-`) removes all whitespace (spaces, tabs, newlines) directly before the tag; a `-` right before a closing delimiter (`-}}`, `-%}`, `-#}`) removes all whitespace directly after the tag. This does not apply to `{{{ }}}`.

**Errors**: raise `TemplateError` with a message that starts with `line N:`, where `N` is the 1-based line on which the offending tag starts, for: an unknown block tag (such as `{% while %}`), an `elif`, `else`, `endif` or `endfor` without a matching open block, a block that is never closed (report the line of its opening tag), an unknown filter, and a `{{`, `{%` or `{#` that is never closed.

## 2. `c/lru.c`: an LRU cache in C

Implement the functions declared in `c/lru.h` (do not change `lru.h`):

- `lru *lru_new(size_t capacity)`: an empty cache that holds at most `capacity` entries; `NULL` if `capacity` is 0.
- `void lru_free(lru *c)`: frees everything; `lru_free(NULL)` does nothing.
- `int lru_put(lru *c, const char *key, const char *value)`: stores copies of `key` and `value` (the caller may free or change its strings afterwards). Returns `1` when the key is new, `0` when an existing key's value was replaced. Either way the key becomes the most recently used. If the cache was full and the key is new, the least recently used entry is removed first. Returns `-1` if memory allocation fails, leaving the cache unchanged.
- `const char *lru_get(lru *c, const char *key)`: the stored value, or `NULL` if the key is absent. A hit makes the key the most recently used; a miss changes nothing. The pointer stays valid until that key is next replaced, removed or evicted, or the cache is freed.
- `int lru_remove(lru *c, const char *key)`: `1` if the key was removed, `0` if it was absent.
- `size_t lru_size(const lru *c)`: the number of entries.
- `size_t lru_keys(const lru *c, const char **out, size_t max)`: writes up to `max` keys into `out`, from the most to the least recently used, and returns how many it wrote.

Requirements: `lru_put`, `lru_get` and `lru_remove` must take O(1) average time; one million mixed operations on a cache with capacity 100 000 must finish in well under a second. The hidden tests compile with `gcc -std=c11 -Wall -Wextra -pedantic -g -fsanitize=address,undefined` and must report no warnings, memory errors or leaks.

## 3. `js/queue.mjs`: an async task queue in JavaScript

Export `class TaskQueue` (ES module):

- `new TaskQueue({ concurrency = 1, timeout = 0 } = {})`.
- `add(fn, { priority = 0, signal } = {})`: queues the task `fn` (a function that returns a value or a promise) and returns a promise for its result. If the function throws or its promise rejects, the returned promise rejects with the same error.
- At most `concurrency` tasks run at the same time. Waiting tasks start in order of higher `priority` first, and in the order they were added when priorities are equal.
- When `add` is called while a slot is free and the queue is not paused, `fn` is called synchronously, before `add` returns.
- If `timeout > 0` and a task has not settled `timeout` milliseconds after it started, its promise rejects with an `Error` whose `name` is `"TimeoutError"`, and its slot is freed at once (the function itself is not stopped; its later result is ignored).
- `signal` is an optional `AbortSignal`. If it is already aborted when `add` is called, or aborts while the task is still waiting, the task is removed from the queue, never runs, and its promise rejects with an `Error` whose `name` is `"AbortError"`. Aborting after the task has started has no effect.
- `pause()` stops starting new tasks (running ones continue); `resume()` starts waiting tasks again, up to the limit.
- `clear()` removes all waiting tasks and rejects their promises with an `Error` whose `name` is `"AbortError"`; running tasks are not affected.
- `onIdle()` returns a promise that resolves once no task is running and none is waiting (at once if that is already the case). A paused queue with waiting tasks is not idle.
- Read-only properties `pending` (number of waiting tasks) and `running` (number of running tasks).
