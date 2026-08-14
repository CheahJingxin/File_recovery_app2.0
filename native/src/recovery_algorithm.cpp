#include "recovery/recovery_algorithm.hpp"
#include <algorithm>
#include <cstdint>

namespace recovery {

namespace {
std::vector<uint8_t> bytes(std::initializer_list<uint8_t> b) { return std::vector<uint8_t>(b); }
std::vector<uint8_t> ascii(const std::string& s) { return std::vector<uint8_t>(s.begin(), s.end()); }
} // namespace

const std::vector<FileSignature>& RecoveryAlgorithm::signature_table() {
    static const std::vector<FileSignature> table = {
        // extension, file_type, header, footer, header_offset, max_size
        {"jpg",  "JPEG",   bytes({0xFF, 0xD8, 0xFF}),                                   bytes({0xFF, 0xD9}), 0, 20 * 1024 * 1024},
        {"png",  "PNG",    bytes({0x89, 0x50, 0x4E, 0x47, 0x0D, 0x0A, 0x1A, 0x0A}),
                            bytes({0x49, 0x45, 0x4E, 0x44, 0xAE, 0x42, 0x60, 0x82}), 0, 20 * 1024 * 1024},
        {"gif",  "GIF",    ascii("GIF89a"),                                              bytes({0x00, 0x3B}), 0, 8 * 1024 * 1024},
        {"gif",  "GIF",    ascii("GIF87a"),                                              bytes({0x00, 0x3B}), 0, 8 * 1024 * 1024},
        {"bmp",  "BMP",    ascii("BM"),                                                  {},                   0, 8 * 1024 * 1024},
        {"tif",  "TIFF",   bytes({0x49, 0x49, 0x2A, 0x00}),                              {},                   0, 40 * 1024 * 1024},
        {"tif",  "TIFF",   bytes({0x4D, 0x4D, 0x00, 0x2A}),                              {},                   0, 40 * 1024 * 1024},
        // MP4/MOV: "ftyp" appears 4 bytes into the file (after the box size field).
        {"mp4",  "MP4/MOV", ascii("ftyp"),                                               {}, 4, 200 * 1024 * 1024},
        // AVI: RIFF....AVI  — "AVI " sits 8 bytes after the RIFF chunk start.
        {"avi",  "AVI",    ascii("AVI "),                                                {}, 8, 200 * 1024 * 1024},
        {"mkv",  "MKV",    bytes({0x1A, 0x45, 0xDF, 0xA3}),                              {},                   0, 200 * 1024 * 1024},
        {"mp3",  "MP3",    ascii("ID3"),                                                 {},                   0, 20 * 1024 * 1024},
        // WAV: RIFF....WAVE — "WAVE" sits 8 bytes after the RIFF chunk start.
        {"wav",  "WAV",    ascii("WAVE"),                                                {}, 8, 60 * 1024 * 1024},
        {"pdf",  "PDF",    ascii("%PDF"),                                                ascii("%%EOF"),       0, 40 * 1024 * 1024},
        {"doc",  "OLE (doc/xls/ppt)", bytes({0xD0, 0xCF, 0x11, 0xE0, 0xA1, 0xB1, 0x1A, 0xE1}), {}, 0, 20 * 1024 * 1024},
        {"zip",  "ZIP/OOXML", bytes({0x50, 0x4B, 0x03, 0x04}),                           {},                   0, 40 * 1024 * 1024},
        {"rar",  "RAR",    bytes({0x52, 0x61, 0x72, 0x21, 0x1A, 0x07}),                  {},                   0, 40 * 1024 * 1024},
        {"7z",   "7-Zip",  bytes({0x37, 0x7A, 0xBC, 0xAF, 0x27, 0x1C}),                  {},                   0, 40 * 1024 * 1024},
        {"iso",  "ISO",    ascii("CD001"),                                               {},                   0, 700 * 1024 * 1024},
        {"db",   "SQLite", ascii(std::string("SQLite format 3") + '\0'),                 {},                   0, 20 * 1024 * 1024},
        {"pst",  "PST",    ascii("!BDN"),                                                {},                   0, 200 * 1024 * 1024},
        {"eml",  "EML",    ascii("Return-Path:"),                                        {},                   0, 5 * 1024 * 1024},
        {"eml",  "EML",    ascii("From:"),                                               {},                   0, 5 * 1024 * 1024},
    };
    return table;
}

bool RecoveryAlgorithm::match_at(const std::vector<uint8_t>& buffer, size_t pos,
                                  const std::vector<uint8_t>& pattern) {
    if (pattern.empty() || pos + pattern.size() > buffer.size()) return false;
    return std::equal(pattern.begin(), pattern.end(), buffer.begin() + pos);
}

size_t RecoveryAlgorithm::find_footer(const std::vector<uint8_t>& buffer, size_t start,
                                       const std::vector<uint8_t>& footer, size_t max_size) {
    size_t search_limit = std::min(buffer.size(), start + max_size);
    for (size_t i = start; i + footer.size() <= search_limit; ++i) {
        if (match_at(buffer, i, footer)) {
            return i + footer.size();
        }
    }
    return SIZE_MAX;
}

std::vector<CarvedChunk> RecoveryAlgorithm::carve(const std::vector<uint8_t>& buffer) {
    std::vector<CarvedChunk> chunks;
    const auto& sigs = signature_table();
    size_t pos = 0;

    while (pos < buffer.size()) {
        bool matched_any = false;

        for (const auto& sig : sigs) {
            if (!match_at(buffer, pos, sig.header)) continue;

            size_t chunk_start = pos >= sig.header_offset ? pos - sig.header_offset : 0;
            size_t chunk_end;

            if (!sig.footer.empty()) {
                size_t footer_end = find_footer(buffer, pos + sig.header.size(), sig.footer, sig.max_size);
                chunk_end = (footer_end == SIZE_MAX)
                                ? std::min(buffer.size(), chunk_start + sig.max_size)
                                : footer_end;
            } else {
                chunk_end = std::min(buffer.size(), chunk_start + sig.max_size);
            }

            if (chunk_end <= chunk_start) continue;

            CarvedChunk chunk;
            chunk.offset = chunk_start;
            chunk.length = chunk_end - chunk_start;
            chunk.extension = sig.extension;
            chunk.file_type = sig.file_type;
            chunks.push_back(chunk);

            pos = chunk_end;
            matched_any = true;
            break;
        }

        if (!matched_any) {
            ++pos;
        }
    }

    return chunks;
}

} // namespace recovery
