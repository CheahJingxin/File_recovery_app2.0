#pragma once
#include <string>
#include "recovery/types.hpp"

namespace recovery {

class MetadataExtractor {
public:
    // Extension without the leading dot, lowercased. Empty if none.
    static std::string extension_of(const std::string& path);

    // Photo vs generic File, based on extension.
    static ItemCategory category_of(const std::string& extension);

    // Path-based confidence heuristic (see spec section 6):
    //   trash / .trashed / recently  -> Excellent
    //   under /sdcard/               -> Good
    //   else                         -> Partial
    // Callers should downgrade to Corrupted separately if magic-byte
    // verification fails or the file is unreadable.
    static ConfidenceLevel confidence_of(const std::string& path);

    // Friendly file-type label used in the UI ("JPEG Image", "PDF Document"...).
    static std::string friendly_type(const std::string& extension);
};

} // namespace recovery
