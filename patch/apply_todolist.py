#!/usr/bin/env python3
"""Adds to-do lists to a CrossPoint Reader source tree.

Usage: python3 apply_todolist.py <path-to-crosspoint-reader> [owner/repo]

With owner/repo, the on-device "Check for updates" asks that GitHub repository's latest
release instead of the official one, so updates keep the lists.

Every change is anchored to a piece of the original code. If CrossPoint changes one of
those places, the script stops with a clear message instead of building something broken.
"""

import re
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent

READER_FILES = ("ListPath.h", "ListCore.h", "ListStore.h", "ListPaper.h", "ListCover.h", "ListCoverImages.h", "ListCoverMaker.h",
                "ListReaderActivity.h", "ListReaderActivity.cpp")
TXT_FILES = ("ListPath.h",)
FONT_FILES = ("patrickhand_11_regular.h", "patrickhand_20_regular.h", "patrickhand_26_regular.h")
NETWORK_FILES = ("ListsWeb.h",)

# All list texts are English (like the rest of the reader's add-on texts).
STRINGS = {
    "english.yaml": {
        "STR_TODO_HINT_SWIPE": "swipe up",
        "STR_TODO_HINT_TAP": "tap",
        "STR_TODO_HINT_HERE": "tap here",
        "STR_TODO_HINT_HOLD": "hold OK",
        "STR_TODO_HIDE_CHECKED": "to hide checked",
        "STR_TODO_SHOW_CHECKED": "to show checked",
        "STR_TODO_EMPTY_TOUCH": "tap a line to write",
        "STR_TODO_EMPTY_KEYS": "press OK to write",
        "STR_TODO_ALL_DONE": "All done",
        "STR_TODO_EDIT": "edit",
        "STR_TODO_DELETE": "delete",
        "STR_TODO_NEW_LIST": "new list",
        "STR_TODO_RENAME": "rename list",
        "STR_TODO_DELETE_LIST": "delete list",
        "STR_TODO_SUBTITLE_ONE": "To-do list",
        "STR_TODO_SUBTITLE_MANY": "open to switch",
        "STR_TODO_CHECK_ALL": "check all",
        "STR_TODO_UNCHECK_ALL": "uncheck all",
        "STR_TODO_DELETE_ALL": "delete all",
        "STR_TODO_COUNT_TOTAL": "total",
        "STR_TODO_COUNT_OPEN": "open",
        "STR_TODO_COUNT_DONE": "done",
        "STR_TODO_DELETE_LIST_ASK": "Delete this list for good?",
        "STR_TODO_ADD_ITEMS": "add items",
        "STR_TODO_UNDO": "undo delete",
        "STR_TODO_TO_UNDO": "to undo",
        "STR_TODO_MENU_HIDE": "hide checked",
        "STR_TODO_MENU_SHOW": "show checked",
        "STR_TODO_KB_ADD": "New items (separate with , or ;)",
        "STR_TODO_KB_EDIT": "Edit item (empty = delete)",
        "STR_TODO_KB_NEW": "Name of the new list",
        "STR_TODO_KB_RENAME": "New name for this list",
        "STR_TODO_NAME_INVALID": "Not a usable list name",
        "STR_TODO_NAME_TAKEN": "A list with this name exists",
        "STR_TODO_SAVE_FAILED": "Could not save the list",
    },
}


def fail(msg: str) -> None:
    print(f"TODOLIST PATCH FAILED: {msg}", file=sys.stderr)
    sys.exit(1)


def replace_once(text: str, old: str, new: str, what: str) -> str:
    count = text.count(old)
    if count != 1:
        fail(f"'{what}': expected the anchor exactly once, found it {count} times. "
             f"CrossPoint probably changed this spot; the patch needs an update.")
    return text.replace(old, new, 1)


OTA_MARKER = "// Crosspoint add-ons: same CrossPoint version, newer add-on build number."
OTA_CODE = (
    '  ' + OTA_MARKER + '\n'
    '  // Add-on builds are named like "2.0.0-todo.12" or "2.0.0-dogear.3": a word after the dash,\n'
    '  // then the build number. Each add-on patch adds this check; only the first one does it.\n'
    '  {\n'
    '    const auto buildOf = [](const char* v) -> long {\n'
    '      const char* dash = strchr(v, \'-\');\n'
    '      if (dash == nullptr) return 0;\n'
    '      const char* dot = strrchr(dash, \'.\');\n'
    '      if (dot == nullptr || dot[1] < \'0\' || dot[1] > \'9\') return -1;\n'
    '      long n = 0;\n'
    '      for (const char* c = dot + 1; *c >= \'0\' && *c <= \'9\'; c++) n = n * 10 + (*c - \'0\');\n'
    '      return n;\n'
    '    };\n'
    '    const long latestBuild = buildOf(latestVersion.c_str());\n'
    '    if (latestBuild > 0) return latestBuild > buildOf(currentVersion);\n'
    '  }\n'
)


def patch_update_check(root):
    """Check for Updates: a newer add-on build for the same CrossPoint version is an update too."""
    ota = root / "src" / "network" / "OtaUpdater.cpp"
    src = ota.read_text(encoding="utf-8")
    if OTA_MARKER in src:
        return  # another add-on did it already
    src = replace_once(src, '  if (strstr(currentVersion, "-rc") != nullptr) {\n',
                       OTA_CODE + '  if (strstr(currentVersion, "-rc") != nullptr) {\n', "update build number")
    ota.write_text(src, encoding="utf-8")


def main() -> None:
    if len(sys.argv) not in (2, 3):
        fail("usage: apply_todolist.py <crosspoint-reader folder> [owner/repo]")
    root = Path(sys.argv[1])
    reader_dir = root / "src" / "activities" / "reader"
    network_dir = root / "src" / "network"
    reader = reader_dir / "ReaderActivity.cpp"
    web = network_dir / "CrossPointWebServer.cpp"
    txt_dir = root / "lib" / "Txt"
    txt = txt_dir / "Txt.cpp"
    for f in (reader, web, txt):
        if not f.is_file():
            fail(f"{f} not found")

    for name in READER_FILES:
        shutil.copy(HERE / "files" / name, reader_dir / name)
    for name in NETWORK_FILES:
        shutil.copy(HERE / "files" / name, network_dir / name)
    for name in TXT_FILES:
        shutil.copy(HERE / "files" / name, txt_dir / name)
    fonts_dir = root / "lib" / "EpdFont" / "builtinFonts"
    if not fonts_dir.is_dir():
        fail(f"{fonts_dir} not found")
    for name in FONT_FILES:
        shutil.copy(HERE / "files" / "fonts" / name, fonts_dir / name)

    # 1) Files in /Lists open as a list instead of the text reader.
    src = reader.read_text(encoding="utf-8")
    if '#include "ListReaderActivity.h"' in src:
        fail("patch is already applied to this tree")
    src = replace_once(src, '#include "EpubReaderActivity.h"\n',
                       '#include "EpubReaderActivity.h"\n#include "ListCore.h"\n#include "ListReaderActivity.h"\n',
                       "reader include")
    src = replace_once(src,
                       "  if (FsHelpers::hasXtcExtension(path)) {\n",
                       "  if (todolist::isListPath(path)) {  // to-do list (Crosspoint-ToDoList)\n"
                       "    activity = makeUniqueNoThrow<ListReaderActivity>(renderer, mappedInput, std::move(path),\n"
                       "                                                     allowFastInitialRefresh);\n"
                       "  } else if (FsHelpers::hasXtcExtension(path)) {\n",
                       "open lists")
    reader.write_text(src, encoding="utf-8")

    # 2) Web addresses for adding entries from a phone or computer.
    src = web.read_text(encoding="utf-8")
    src = replace_once(src, '#include "CrossPointWebServer.h"\n',
                       '#include "CrossPointWebServer.h"\n#include "ListsWeb.h"\n', "web include")
    old_route = '  server->on("/api/files", HTTP_GET, [this] { handleFileListData(); });\n'
    new_route = '        {"/api/files", HTTP_GET, [](S& s) { s.handleFileListData(); }, nullptr},\n'
    if old_route in src:  # CrossPoint 2.0: routes registered one by one
        src = replace_once(src, old_route,
                           old_route +
                           '  // to-do lists (Crosspoint-ToDoList)\n'
                           '  server->on("/api/lists", HTTP_GET, [this] { todolist::handleListIndex(*server); });\n'
                           '  server->on("/api/lists/add", HTTP_POST, [this] { todolist::handleListAdd(*server); });\n',
                           "web routes")
    else:  # CrossPoint 2.1+: one route table
        src = replace_once(src, new_route,
                           new_route +
                           '        // to-do lists (Crosspoint-ToDoList)\n'
                           '        {"/api/lists", HTTP_GET, [](S& s) { todolist::handleListIndex(*s.server); }, nullptr},\n'
                           '        {"/api/lists/add", HTTP_POST, [](S& s) { todolist::handleListAdd(*s.server); }, nullptr},\n',
                           "web routes")
    web.write_text(src, encoding="utf-8")

    # 3) First start: an empty "To do" list in /Lists, so there is always one to open.
    main = root / "src" / "main.cpp"
    src = main.read_text(encoding="utf-8")
    src = replace_once(src, '#include "SdCardFontSystem.h"\n',
                       '#include "SdCardFontSystem.h"\n#include "activities/reader/ListStore.h"\n', "main include")
    # The font call gained arguments in CrossPoint 2.1, so match the line whatever its arguments.
    starter = re.findall(r"^  sdFontSystem\.begin\(renderer[^;\n]*\);\n", src, flags=re.M)
    if len(starter) != 1:
        fail(f"'starter list': expected the anchor exactly once, found it {len(starter)} times. "
             "CrossPoint probably changed this spot; the patch needs an update.")
    src = replace_once(src, starter[0],
                       starter[0] +
                       "  todolist::ensureStarterList();  // Crosspoint-ToDoList\n"
                       "  todolist::ensureCover();\n",
                       "starter list")
    main.write_text(src, encoding="utf-8")

    # 3b) On the home screen every list shows one of the five notepad covers.
    src = txt.read_text(encoding="utf-8")
    src = replace_once(src, '#include "TxtToHtml.h"\n',
                       '#include "ListPath.h"\n#include "TxtToHtml.h"\n', "txt include")
    src = replace_once(src,
                       "std::string Txt::findCompanionCoverImage(const std::string& filepath) {\n",
                       "std::string Txt::findCompanionCoverImage(const std::string& filepath) {\n"
                       "  if (todolist::isListPath(filepath)) {  // to-do list notepad cover (Crosspoint-ToDoList)\n"
                       "    const std::string named = todolist::namedCoverPath(filepath);  // with the list name\n"
                       "    if (Storage.exists(named.c_str())) return named;\n"
                       "    const std::string listCover = todolist::coverPath(todolist::coverIndexFor(filepath));\n"
                       "    if (Storage.exists(listCover.c_str())) return listCover;\n"
                       "  }\n",
                       "list covers")
    txt.write_text(src, encoding="utf-8")

    # 3c) The keyboard can stay in capitals (list names are written in capitals, like the headline).
    kb_h = root / "src" / "activities" / "util" / "KeyboardEntryActivity.h"
    kb_cpp = root / "src" / "activities" / "util" / "KeyboardEntryActivity.cpp"
    src = kb_h.read_text(encoding="utf-8")
    src = replace_once(src, "  bool preventAutoSleep() override { return true; }\n",
                       "  bool preventAutoSleep() override { return true; }\n"
                       "  // Start in upper case and stay there (Crosspoint-ToDoList: list names).\n"
                       "  void setCapsLock() { capsLock = true; }\n"
                       "  // No tips above the keys (Crosspoint-ToDoList: they name keys the X4 Pro does not have).\n"
                       "  void hideTips() { tipsHidden = true; }\n", "keyboard caps setter")
    src = replace_once(src, "  bool shifted = false;\n",
                       "  bool shifted = false;\n  bool capsLock = false;\n  bool tipsHidden = false;\n", "keyboard caps flag")
    kb_h.write_text(src, encoding="utf-8")
    src = kb_cpp.read_text(encoding="utf-8")
    src = replace_once(src, "  shifted = false;\n  symbols = false;\n  urlPanel = false;\n  cursorMode = false;\n",
                       "  shifted = capsLock;\n  symbols = false;\n  urlPanel = false;\n  cursorMode = false;\n",
                       "keyboard starts in caps")
    src = replace_once(src, "      if (shifted && !symbols) {\n        shifted = false;  // shift auto-releases after one character\n",
                       "      if (shifted && !symbols && !capsLock) {\n        shifted = false;  // shift auto-releases after one character\n",
                       "keyboard keeps caps")
    src = replace_once(src, "  if (kbRect.y - tipsTop >= tipsHeight) {\n",
                       "  if (!tipsHidden && kbRect.y - tipsTop >= tipsHeight) {\n", "keyboard tips")
    kb_cpp.write_text(src, encoding="utf-8")

    # 3d) Library: a list changes size with every tick, so the "recent" rows must not match it by
    # size, or the list shows twice (once pinned on top, once in the list). Lists match by path.
    lib = root / "src" / "activities" / "library" / "LibraryListActivity.cpp"
    src = lib.read_text(encoding="utf-8")
    src = replace_once(src, '#include "RecentBooksStore.h"\n',
                       '#include "RecentBooksStore.h"\n#include "activities/reader/ListPath.h"\n', "library include")
    src = replace_once(src, '      if (Storage.openFileForRead("LIB", path.c_str(), file)) {\n',
                       '      if (!todolist::isListPath(path) && Storage.openFileForRead("LIB", path.c_str(), file)) {\n',
                       "library recent lists")
    lib.write_text(src, encoding="utf-8")

    # 3e) Back on the home screen: if the last list was deleted (e.g. in the library), a fresh
    # empty "TO DO" appears right away, not only after a restart.
    home = root / "src" / "activities" / "home" / "HomeActivity.cpp"
    src = home.read_text(encoding="utf-8")
    src = replace_once(src, '#include "RecentBooksStore.h"\n',
                       '#include "RecentBooksStore.h"\n#include "activities/reader/ListStore.h"\n', "home include")
    src = replace_once(src, "void HomeActivity::onEnter() {\n  Activity::onEnter();\n",
                       "void HomeActivity::onEnter() {\n  Activity::onEnter();\n"
                       "  todolist::ensureStarterList();  // Crosspoint-ToDoList: there is always one list,\n"
                       "  if (todolist::starterJustCreated()) {  // and a fresh one shows on the home screen\n"
                       "    todolist::starterJustCreated() = false;\n"
                       "    RECENT_BOOKS.addBook(todolist::pathFor(\"TO DO\"), \"TO DO\", todolist::listsSubtitle(todolist::pathFor(\"TO DO\")), \"\");\n"
                       "    RECENT_BOOKS.saveToFile();\n"
                       "  }\n",
                       "home starter list")
    home.write_text(src, encoding="utf-8")

    # 3f) "Check for Updates" also finds newer builds of the add-on.
    patch_update_check(root)

    # 4) Texts. Languages without their own entry fall back to English.
    translations = root / "lib" / "I18n" / "translations"
    for file_name, entries in STRINGS.items():
        yaml_file = translations / file_name
        if not yaml_file.is_file():
            fail(f"'translations': {file_name} not found")
        text = yaml_file.read_text(encoding="utf-8")
        for key, value in entries.items():
            if f"\n{key}:" in text:
                fail(f"'translations': {key} already exists in {file_name}")
            text = text.rstrip("\n") + f'\n{key}: "{value}"\n'
        yaml_file.write_text(text, encoding="utf-8")

    # 5) On-device updates come from this repository's releases (they include the lists).
    if len(sys.argv) == 3:
        repo = sys.argv[2].strip()
        if repo.count("/") != 1 or not all(part for part in repo.split("/")):
            fail(f"'{repo}' is not in owner/repo form")
        ota = network_dir / "OtaUpdater.cpp"
        ota_src = replace_once(ota.read_text(encoding="utf-8"),
                               '"https://api.github.com/repos/crosspoint-reader/crosspoint-reader/releases/latest"',
                               f'"https://api.github.com/repos/{repo}/releases/latest"', "update source")
        ota.write_text(ota_src, encoding="utf-8")
    print("To-do list patch applied.")


if __name__ == "__main__":
    main()
