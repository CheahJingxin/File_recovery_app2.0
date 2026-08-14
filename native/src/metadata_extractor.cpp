#include "recovery/metadata_extractor.hpp"
#include <algorithm>
#include <map>

namespace recovery {

std::string MetadataExtractor::extension_of(const std::string& path) {
    auto dot = path.find_last_of('.');
    auto slash = path.find_last_of("/\\");
    if (dot == std::string::npos) return "";
    if (slash != std::string::npos && dot < slash) return "";

    std::string ext = path.substr(dot + 1);
    std::transform(ext.begin(), ext.end(), ext.begin(), ::tolower);
    return ext;
}

ItemCategory MetadataExtractor::category_of(const std::string& extension) {
    static const std::vector<std::string> photo_exts = {
        "jpg", "jpeg", "png", "gif", "bmp", "tif", "tiff", "heic", "webp", "raw"
    };
    if (std::find(photo_exts.begin(), photo_exts.end(), extension) != photo_exts.end()) {
        return ItemCategory::Photo;
    }
    return ItemCategory::File;
}

ConfidenceLevel MetadataExtractor::confidence_of(const std::string& path) {
    std::string lower = path;
    std::transform(lower.begin(), lower.end(), lower.begin(), ::tolower);

    if (lower.find("trash") != std::string::npos ||
        lower.find(".trashed") != std::string::npos ||
        lower.find("recently") != std::string::npos) {
        return ConfidenceLevel::Excellent;
    }
    if (lower.find("/sdcard/") != std::string::npos ||
        lower.find("/storage/emulated/0/") != std::string::npos) {
        return ConfidenceLevel::Good;
    }
    return ConfidenceLevel::Partial;
}

std::string MetadataExtractor::friendly_type(const std::string& extension) {
    static const std::map<std::string, std::string> labels = {
        {"jpg", "JPEG Image"}, {"jpeg", "JPEG Image"}, {"png", "PNG Image"},
        {"gif", "GIF Image"}, {"bmp", "Bitmap Image"}, {"tif", "TIFF Image"},
        {"mp4", "MP4 Video"}, {"mov", "QuickTime Video"}, {"avi", "AVI Video"},
        {"mkv", "Matroska Video"}, {"mp3", "MP3 Audio"}, {"wav", "WAV Audio"},
        {"pdf", "PDF Document"}, {"doc", "Office Document"}, {"zip", "ZIP Archive"},
        {"rar", "RAR Archive"}, {"7z", "7-Zip Archive"}, {"iso", "Disk Image"},
        {"db", "SQLite Database"}, {"pst", "Outlook Data File"}, {"eml", "Email Message"},
    };
    auto it = labels.find(extension);
    return it != labels.end() ? it->second : "Unknown File";
}

} // namespace recovery
