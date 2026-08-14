#pragma once
#include <cstdint>
#include <string>
#include <vector>
#include "recovery/types.hpp"

namespace recovery {

// A carved chunk found inside a raw byte buffer, ready to be written to
// data/carve_cache/<scan_id>/carved_<offset>.<ext> by fs_scanner.
struct CarvedChunk {
    size_t offset = 0;
    size_t length = 0;
    std::string extension;
    std::string file_type;
};

class RecoveryAlgorithm {
public:
    // Returns the built-in signature table (JPG, PNG, GIF, BMP, TIFF,
    // MP4/MOV, AVI, MKV, MP3, WAV, PDF, OLE, ZIP/OOXML, RAR, 7z, ISO,
    // SQLite, PST, EML).
    static const std::vector<FileSignature>& signature_table();

    // Scans `buffer` for every signature in the table and returns the
    // chunks found, in offset order. Overlapping matches are resolved by
    // keeping the first (lowest-offset) hit.
    static std::vector<CarvedChunk> carve(const std::vector<uint8_t>& buffer);

private:
    static bool match_at(const std::vector<uint8_t>& buffer, size_t pos,
                          const std::vector<uint8_t>& pattern);
    static size_t find_footer(const std::vector<uint8_t>& buffer, size_t start,
                               const std::vector<uint8_t>& footer, size_t max_size);
};

} // namespace recovery
