// UsbManager is small enough to be fully implemented inline in
// include/recovery/usb_manager.hpp. This translation unit exists for
// project-layout parity with the spec and to give the linker an object
// file even if that changes later.
#include "recovery/usb_manager.hpp"

namespace recovery {
// Intentionally empty — see usb_manager.hpp for the implementation.
} // namespace recovery
