third_party/platform-tools/
===========================

Optional: put a copy of Android Platform Tools here (adb.exe and its
supporting DLLs) if you don't want to rely on adb being present on PATH.

Download: https://developer.android.com/tools/releases/platform-tools

AdbClient::resolve_adb_path() checks locations in this order:
  1. FILE_RECOVERY_ADB_PATH environment variable (absolute path to adb.exe)
  2. third_party/platform-tools/adb.exe (this folder)
  3. "adb" on PATH

This folder is empty by default (adb.exe is not redistributed with this
project — download it yourself from the link above, or set
FILE_RECOVERY_ADB_PATH to wherever you already have it installed, e.g.
alongside Android Studio's SDK).
