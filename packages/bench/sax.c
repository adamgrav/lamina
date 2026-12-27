// Benchmark only. Own every extracted field to match the Blood API. Merge
// adjacent character callbacks (including entities and split UTF-8 bytes)
// within each text node. The 4 MiB limit applies to input bytes. Parser
// depth and recovery follow libxml2, including any implicit elements.
#include <libxml/HTMLparser.h>
#include <libxml/parser.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>

typedef struct {
    size_t value;
    int href;
} Item;

typedef struct {
    Item *items;
    uint64_t count;
    uint64_t capacity;
    char *image;
    size_t image_len;
    int flags;
    int depth;
    int inside;
    int skip;
    int preferred;
    int done;
    int failed;
    // Each item stores an offset into one owned array. The uncommitted
    // tail joins split character callbacks, including partial references.
    char *data;
    size_t used;
    size_t node;
    size_t bytes;
} Result;

static int is_space(unsigned char c) {
    return c == ' ' || c == '\t' || c == '\n' || c == '\f' || c == '\r';
}

static unsigned char lower(unsigned char c) {
    return c >= 'A' && c <= 'Z' ? (unsigned char)(c + ('a' - 'A')) : c;
}

static int ieq(const char *a, const char *b) {
    for (;;) {
        unsigned char x = lower((unsigned char)*a++);
        unsigned char y = lower((unsigned char)*b++);
        if (x != y) return 0;
        if (!x) return 1;
    }
}

static int contains_lower(const char *s, const char *needle) {
    size_t n = strlen(needle);
    for (; *s; s++) {
        if (lower((unsigned char)*s) != (unsigned char)needle[0]) continue;
        size_t i = 1;
        while (i < n && s[i] && lower((unsigned char)s[i]) == (unsigned char)needle[i]) i++;
        if (i == n) return 1;
    }
    return 0;
}

static char *duplicate(const char *s, size_t n) {
    char *out = malloc(n + 1);
    if (!out) return NULL;
    if (n) memcpy(out, s, n);
    out[n] = 0;
    return out;
}

static const char *attribute(const xmlChar **atts, const char *name) {
    if (!atts) return "";
    for (int i = 0; atts[i]; i += 2) {
        if (strcmp((const char *)atts[i], name) == 0) {
            return atts[i + 1] ? (const char *)atts[i + 1] : "";
        }
    }
    return "";
}

static void clear_page(Result *r) {
    r->used = 0;
    r->node = 0;
    r->count = 0;
    free(r->image);
    r->image = NULL;
    r->image_len = 0;
    r->flags = 0;
    r->preferred = 0;
}

static void add_item(Result *r, int href, size_t offset) {
    if (r->failed) return;
    if (r->count == r->capacity) {
        uint64_t cap = r->capacity ? r->capacity * 2 : 16;
        Item *items = realloc(r->items, (size_t)cap * sizeof(*items));
        if (!items) { r->failed = 1; return; }
        r->items = items;
        r->capacity = cap;
    }
    r->items[r->count].value = offset;
    r->items[r->count].href = href;
    r->count++;
}

static void append(Result *r, const char *s, size_t n) {
    if (!n || r->failed) return;
    if (n >= SIZE_MAX - r->used) { r->failed = 1; return; }
    size_t need = r->used + n + 1;
    if (need > r->bytes) {
        size_t bytes = r->bytes ? r->bytes : 256;
        while (bytes < need) {
            if (bytes > SIZE_MAX / 2) { bytes = need; break; }
            bytes *= 2;
        }
        char *data = realloc(r->data, bytes);
        if (!data) { r->failed = 1; return; }
        r->data = data;
        r->bytes = bytes;
    }
    memcpy(r->data + r->used, s, n);
    r->used += n;
}

static void flush(Result *r, int href) {
    if (r->failed || r->used == r->node) return;
    size_t start = r->node;
    while (start < r->used && is_space((unsigned char)r->data[start])) start++;
    while (r->used > start && is_space((unsigned char)r->data[r->used - 1])) r->used--;
    if (r->used > start) {
        r->data[r->used++] = '\0';
        add_item(r, href, start);
        r->node = r->used;
    } else {
        r->used = r->node;
    }
}

static int enter_node(Result *r, int depth) {
    if (r->done) return 0;
    if (depth <= r->skip) r->skip = -1;
    if (depth <= r->inside) { r->done = 1; return 0; }
    return r->skip < 0;
}

static void on_start(void *ctx, const xmlChar *name, const xmlChar **atts) {
    Result *r = ctx;
    if (r->done) return;
    flush(r, 0);
    int depth = r->depth;
    int visible = enter_node(r, depth);
    if (!r->done && visible) {
        const char *tag = (const char *)name;
        const char *id = attribute(atts, "id");
        if (strcmp(tag, "script") == 0 || strcmp(tag, "style") == 0 ||
            strcmp(tag, "noscript") == 0 || strcmp(tag, "nav") == 0 || ieq(id, "nav")) {
            r->skip = depth;
        } else {
            if (r->inside < 0 && ieq(id, "content")) {
                clear_page(r);
                r->flags |= 4;
                r->inside = depth;
            }
            if (strcmp(tag, "input") == 0) {
                if (ieq(attribute(atts, "name"), "pass1") ||
                    ieq(attribute(atts, "type"), "password")) r->flags |= 1;
                if (ieq(attribute(atts, "name"), "security_code")) r->flags |= 2;
            } else if (strcmp(tag, "img") == 0 && !r->preferred) {
                const char *src = attribute(atts, "src");
                r->preferred = contains_lower(src, "captchasecurityimages");
                if (!r->image || !*r->image || r->preferred) {
                    free(r->image);
                    r->image_len = strlen(src);
                    r->image = duplicate(src, r->image_len);
                    if (!r->image) r->failed = 1;
                }
            } else if (strcmp(tag, "a") == 0) {
                const char *href = attribute(atts, "href");
                append(r, href, strlen(href));
                flush(r, 1);
            }
        }
    }
    r->depth++;
}

static void on_end(void *ctx, const xmlChar *name) {
    (void)name;
    Result *r = ctx;
    if (r->done) return;
    flush(r, 0);
    if (r->depth > 0) r->depth--;
    enter_node(r, r->depth);
}

static void on_chars(void *ctx, const xmlChar *ch, int len) {
    Result *r = ctx;
    if (!enter_node(r, r->depth)) return;
    if (len > 0) append(r, (const char *)ch, (size_t)len);
}

static void on_markup(void *ctx) {
    Result *r = ctx;
    if (r->done) return;
    flush(r, 0);
    enter_node(r, r->depth);
}

static void on_comment(void *ctx, const xmlChar *value) {
    (void)value;
    on_markup(ctx);
}

static void on_pi(void *ctx, const xmlChar *target, const xmlChar *data) {
    (void)target;
    (void)data;
    on_markup(ctx);
}

static void on_cdata(void *ctx, const xmlChar *value, int len) {
    (void)value;
    (void)len;
    on_markup(ctx);
}

static void on_document(void *ctx) {
    Result *r = ctx;
    if (!r->done) flush(r, 0);
}

static xmlParserInputPtr reject_entity(void *ctx, const xmlChar *public_id, const xmlChar *system_id) {
    (void)ctx;
    (void)public_id;
    (void)system_id;
    return NULL;
}

static void free_result(Result *r) {
    if (!r) return;
    clear_page(r);
    free(r->items);
    free(r->data);
    free(r);
}

void *lamina_sax(const unsigned char *data, int length) {
    if (!data || length <= 0 || length > 4194304) return NULL;
    Result *r = calloc(1, sizeof(*r));
    if (!r) return NULL;
    r->inside = -1;
    r->skip = -1;

    xmlSAXHandler sax;
    memset(&sax, 0, sizeof(sax));
    sax.initialized = 1;
    sax.startElement = on_start;
    sax.endElement = on_end;
    sax.characters = on_chars;
    sax.ignorableWhitespace = on_chars;
    sax.comment = on_comment;
    sax.processingInstruction = on_pi;
    sax.cdataBlock = on_cdata;
    sax.endDocument = on_document;
    sax.resolveEntity = reject_entity;

    htmlParserCtxtPtr ctxt = htmlCreatePushParserCtxt(
        &sax, r, NULL, 0, NULL, XML_CHAR_ENCODING_UTF8);
    if (!ctxt) { free_result(r); return NULL; }
    htmlCtxtUseOptions(ctxt, XML_PARSE_RECOVER | XML_PARSE_NOERROR |
                            XML_PARSE_NOWARNING | XML_PARSE_NONET);
    for (int offset = 0; offset < length && !r->failed; offset += 65536) {
        int n = length - offset < 65536 ? length - offset : 65536;
        int rc = htmlParseChunk(ctxt, (const char *)data + offset, n, 0);
        if (rc == XML_ERR_NO_MEMORY) r->failed = 1;
    }
    // RECOVER accepts markup errors, e.g. HTML5 tags on older libxml2s.
    if (htmlParseChunk(ctxt, NULL, 0, 1) == XML_ERR_NO_MEMORY) r->failed = 1;
    htmlFreeParserCtxt(ctxt);
    on_document(r);
    if (r->failed) { free_result(r); return NULL; }
    return r;
}

void lamina_free(void *handle) {
    free_result(handle);
}

const char *lamina_image(void *handle) {
    Result *r = handle;
    return r && r->image ? r->image : "";
}

int lamina_flags(void *handle) {
    Result *r = handle;
    return r ? r->flags : 0;
}

uint64_t lamina_count(void *handle) {
    Result *r = handle;
    return r ? r->count : 0;
}

int lamina_href(void *handle, uint64_t i) {
    Result *r = handle;
    if (!r || i >= r->count) return 0;
    return r->items[i].href;
}

const char *lamina_value(void *handle, uint64_t i) {
    Result *r = handle;
    if (!r || i >= r->count) return "";
    return r->data + r->items[i].value;
}

uint64_t lamina_image_length(void *handle) {
    Result *r = handle;
    return r ? r->image_len : 0;
}
