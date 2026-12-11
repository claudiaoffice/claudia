"""How much a font may take to download (D1803): one place for the starter set's fetch and a server's Get."""

#: The most bytes of one downloaded file: a font file, or a release archive.
MAX_FILE_BYTES = 16 * 1024 * 1024
#: The most bytes a Get of one family downloads.
MAX_FAMILY_BYTES = 64 * 1024 * 1024
