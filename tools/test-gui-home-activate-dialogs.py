#!/usr/bin/env python3
"""Execute production ActivateWindow_Internal and GUIBuiltins::ActivateWindow with a stub manager.

Extracts IsDismissibleOnHomeActivate, ActivateWindow_Internal, HasModalDialog,
GetTopmostDialog, IsModalDialogTopmost, and IsDialogTopmost from GUIWindowManager.cpp
plus ActivateWindow<Replace> from GUIBuiltins.cpp, and runs them against modal dialog stacks
under ASan+UBSan.
"""
import argparse
from pathlib import Path
import re
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
WM_SOURCE = 'xbmc/guilib/GUIWindowManager.cpp'
BUILTIN_SOURCE = 'xbmc/interfaces/builtins/GUIBuiltins.cpp'
BASELINE = 'a439ac1d20e'

WM_SIGNATURES = [
    'void CGUIWindowManager::ActivateWindow_Internal(',
    'bool CGUIWindowManager::HasModalDialog(bool ignoreClosing) const',
    'int CGUIWindowManager::GetTopmostDialog(bool modal, bool ignoreClosing) const',
    'bool CGUIWindowManager::IsModalDialogTopmost(int id) const',
    'bool CGUIWindowManager::IsDialogTopmost(int id, bool modal',
]
OPTIONAL_WM_SIGNATURES = [
    'bool IsDismissibleOnHomeActivate(',
]
BUILTIN_SIGNATURES = [
    'static int ActivateWindow(const std::vector<std::string>& params2)',
]


def extract_method(source, signature, include_template=False):
    start = source.index(signature)
    if include_template:
        line_start = source.rfind('\n', 0, start)
        prev_line_start = source.rfind('\n', 0, max(0, line_start))
        prev_line = source[prev_line_start + 1:line_start]
        if 'template<' in prev_line:
            start = prev_line_start + 1
    masked = re.sub(
        r'//[^\n]*|/\*[\s\S]*?\*/|"(?:\\.|[^"\\])*"',
        lambda match: ' ' * len(match.group()),
        source,
    )
    brace = masked.index('{', start)
    end = brace + 1
    depth = 1
    while depth:
        depth += (masked[end] == '{') - (masked[end] == '}')
        end += 1
    return source[start:end]


FIXTURE = r'''
#include <algorithm>
#include <iostream>
#include <memory>
#include <mutex>
#include <stdexcept>
#include <string>
#include <unordered_map>
#include <vector>

static unsigned checks = 0;
static void Check(bool value, const std::string& what)
{
  ++checks;
  if (!value)
    throw std::runtime_error(what);
}

enum ANIMATION_TYPE
{
  ANIM_TYPE_WINDOW_CLOSE = -1,
};

constexpr int WINDOW_INVALID = 9999;
constexpr int WINDOW_ID_MASK = 0xffff;
constexpr int WINDOW_HOME = 10000;
constexpr int WINDOW_SETTINGS = 10004;
constexpr int WINDOW_VIDEO_NAV = 10025;
constexpr int WINDOW_STARTUP_ANIM = 10000 + 299;
constexpr int WINDOW_START = 9998;
constexpr int WINDOW_SCREENSAVER = 12900;

constexpr int WINDOW_DIALOG_YES_NO = 10100;
constexpr int WINDOW_DIALOG_PROGRESS = 10101;
constexpr int WINDOW_DIALOG_KEYBOARD = 10103;
constexpr int WINDOW_DIALOG_SUB_MENU = 10105;
constexpr int WINDOW_DIALOG_CONTEXT_MENU = 10106;
constexpr int WINDOW_DIALOG_NOTIFICATION = 10107;
constexpr int WINDOW_DIALOG_NUMERIC = 10109;
constexpr int WINDOW_DIALOG_BUTTON_MENU = 10111;
constexpr int WINDOW_DIALOG_PLAYER_CONTROLS = 10114;
constexpr int WINDOW_DIALOG_PLAYER_PROCESS_INFO = 10116;
constexpr int WINDOW_DIALOG_MUSIC_OSD = 10120;
constexpr int WINDOW_DIALOG_VIS_SETTINGS = 10121;
constexpr int WINDOW_DIALOG_VIS_PRESET_LIST = 10122;
constexpr int WINDOW_DIALOG_VIDEO_OSD_SETTINGS = 10123;
constexpr int WINDOW_DIALOG_AUDIO_OSD_SETTINGS = 10124;
constexpr int WINDOW_DIALOG_VIDEO_BOOKMARKS = 10125;
constexpr int WINDOW_DIALOG_FILE_BROWSER = 10126;
constexpr int WINDOW_DIALOG_SONG_INFO = 10135;
constexpr int WINDOW_DIALOG_BUSY = 10138;
constexpr int WINDOW_DIALOG_PICTURE_INFO = 10139;
constexpr int WINDOW_DIALOG_FULLSCREEN_INFO = 10142;
constexpr int WINDOW_DIALOG_ADDON_INFO = 10146;
constexpr int WINDOW_DIALOG_TEXT_VIEWER = 10147;
constexpr int WINDOW_DIALOG_MEDIA_FILTER = 10152;
constexpr int WINDOW_DIALOG_SUBTITLES = 10153;
constexpr int WINDOW_DIALOG_CMS_OSD_SETTINGS = 10157;
constexpr int WINDOW_DIALOG_SUBTITLE_OSD_SETTINGS = 10159;
constexpr int WINDOW_DIALOG_BUSY_NOCANCEL = 10160;
constexpr int WINDOW_DIALOG_PVR_GUIDE_INFO = 10600;
constexpr int WINDOW_DIALOG_PVR_RECORDING_INFO = 10601;
constexpr int WINDOW_DIALOG_SELECT = 12000;
constexpr int WINDOW_DIALOG_MUSIC_INFO = 12001;
constexpr int WINDOW_DIALOG_OK = 12002;
constexpr int WINDOW_DIALOG_VIDEO_INFO = 12003;
constexpr int WINDOW_FULLSCREEN_VIDEO = 12005;
constexpr int WINDOW_DIALOG_VIDEO_OSD = 12901;

constexpr int WINDOW_CUSTOM_1114 = 11114;
constexpr int WINDOW_PYTHON_MODAL = 13001;

constexpr int GUI_MSG_WINDOW_INIT = 1;
constexpr int ACTION_ERROR = 999;
constexpr int LOGDEBUG = 0;
constexpr int LOGINFO = 1;
constexpr int LOGERROR = 2;

struct CLog
{
  template<typename... Args>
  static void Log(int, const char*, Args&&...) {}
};

struct CAction
{
  int id;
  explicit CAction(int i) : id(i) {}
};

struct CGUIMessage
{
  int msg;
  int sender;
  int control;
  int param1;
  int param2;
  std::vector<std::string> params;
  CGUIMessage(int m, int s, int c, int p1 = 0, int p2 = 0)
    : msg(m), sender(s), control(c), param1(p1), param2(p2) {}
  void SetStringParams(const std::vector<std::string>& p) { params = p; }
};

using CCriticalSection = std::recursive_mutex;

struct CSingleExit
{
  explicit CSingleExit(CCriticalSection&) {}
};

struct CWinSystem
{
  CCriticalSection ctx;
  CCriticalSection& GetGfxContext() { return ctx; }
};

struct CApplicationPowerHandling
{
  int wakeCalls = 0;
  void WakeUpScreenSaverAndDPMS() { ++wakeCalls; }
};

struct CAppComponents
{
  std::shared_ptr<CApplicationPowerHandling> power = std::make_shared<CApplicationPowerHandling>();
  template<typename T>
  std::shared_ptr<T> GetComponent() const
  {
    return power;
  }
};

struct CPasswordManager
{
  std::string lastSource;
  void SetMediaSourcePath(const std::string& p) { lastSource = p; }
  bool CheckMenuLock(int) { return true; }
};
static CPasswordManager g_passwordManager;

struct CSkinInfo
{
  int GetStartWindow() const { return WINDOW_HOME; }
};
static std::shared_ptr<CSkinInfo> g_SkinInfo = std::make_shared<CSkinInfo>();

struct CGUIControlsInfoProvider
{
  int nextWindow = WINDOW_INVALID;
  int prevWindow = WINDOW_INVALID;
  void SetNextWindow(int id) { nextWindow = id; }
  void SetPreviousWindow(int id) { prevWindow = id; }
};

struct CGUIInfoProviders
{
  CGUIControlsInfoProvider controls;
  CGUIControlsInfoProvider& GetGUIControlsInfoProvider() { return controls; }
};

struct CGUIInfoManager
{
  CGUIInfoProviders providers;
  CGUIInfoProviders& GetInfoProviders() { return providers; }
};

struct CGUIAudioManager
{
  int errorSounds = 0;
  void PlayActionSound(const CAction& action)
  {
    if (action.id == ACTION_ERROR)
      ++errorSounds;
  }
};

class CGUIWindowManager;
static CGUIWindowManager* g_wm = nullptr;

class CGUIWindow
{
public:
  CGUIWindow(int id, bool dialog, bool modal, bool closing = false)
    : m_id(id), m_dialog(dialog), m_modal(modal), m_closing(closing) {}
  virtual ~CGUIWindow() = default;

  int GetID() const { return m_id; }
  bool IsDialog() const { return m_dialog; }
  bool IsModalDialog() const { return m_modal; }
  bool CanBeActivated() const { return true; }
  bool IsDialogRunning() const { return m_running; }
  bool IsMediaWindow() const { return m_mediaWindow; }
  bool IsAnimating(ANIMATION_TYPE) const { return m_closing; }

  virtual void Close(bool forceClose = false, int nextWindowID = 0, bool enableSound = true);
  virtual bool OnMessage(CGUIMessage& message);

  int m_id;
  bool m_dialog;
  bool m_modal;
  bool m_closing;
  bool m_running = true;
  bool m_mediaWindow = false;
  int closeCount = 0;
  int initCount = 0;
  bool lastForceClose = false;
};

class CGUIMediaWindow : public CGUIWindow
{
public:
  using CGUIWindow::CGUIWindow;
  bool IsSameStartFolder(const std::string&) const { return true; }
};

class CGUIDialog : public CGUIWindow
{
public:
  using CGUIWindow::CGUIWindow;
  void Open(const std::string& = "") {}
};

class CGUIWindowManager
{
public:
  int activeWindow = WINDOW_HOME;
  std::vector<int> m_windowHistory;
  std::vector<std::shared_ptr<CGUIWindow>> m_activeDialogs;
  std::unordered_map<int, std::shared_ptr<CGUIWindow>> m_windows;
  std::vector<int> closeOrder;
  std::vector<int> windowDeactivated;
  std::vector<int> windowActivated;
  int dirtyMarks = 0;

  CGUIWindowManager() { g_wm = this; }

  void AddWin(const std::shared_ptr<CGUIWindow>& w) { m_windows[w->GetID()] = w; }
  void OpenDialog(const std::shared_ptr<CGUIWindow>& d)
  {
    m_windows[d->GetID()] = d;
    m_activeDialogs.push_back(d);
  }
  void RemoveDialog(int id)
  {
    m_activeDialogs.erase(
        std::remove_if(m_activeDialogs.begin(), m_activeDialogs.end(),
                       [id](const std::shared_ptr<CGUIWindow>& d) { return d->GetID() == id; }),
        m_activeDialogs.end());
  }

  CGUIWindow* GetWindow(int id) const
  {
    auto it = m_windows.find(id);
    return it == m_windows.end() ? nullptr : it->second.get();
  }
  CGUIDialog* GetDialog(int id) const
  {
    return dynamic_cast<CGUIDialog*>(GetWindow(id));
  }
  int GetActiveWindow() const { return activeWindow; }
  bool IsWindowActive(int id) const { return activeWindow == id; }
  void MarkDirty() { ++dirtyMarks; }
  void CloseWindowSync(CGUIWindow* w, int nextId = 0)
  {
    windowDeactivated.push_back(w->GetID());
    w->Close(false, nextId);
  }
  void AddToWindowHistory(int id)
  {
    m_windowHistory.push_back(id);
    activeWindow = id;
  }

  void ActivateWindow(int iWindowID,
                      const std::vector<std::string>& params = {},
                      bool swappingWindows = false,
                      bool force = false)
  {
    ActivateWindow_Internal(iWindowID, params, swappingWindows, force);
  }

  void ActivateWindow_Internal(int iWindowID,
                               const std::vector<std::string>& params,
                               bool swappingWindows,
                               bool force = false);
  bool HasModalDialog(bool ignoreClosing) const;
  int GetTopmostDialog(bool modal, bool ignoreClosing) const;
  bool IsModalDialogTopmost(int id) const;
  bool IsDialogTopmost(int id, bool modal = false) const;
};

void CGUIWindow::Close(bool forceClose, int, bool)
{
  ++closeCount;
  lastForceClose = forceClose;
  if (m_dialog && g_wm)
  {
    g_wm->closeOrder.push_back(m_id);
    g_wm->RemoveDialog(m_id);
  }
}

bool CGUIWindow::OnMessage(CGUIMessage& message)
{
  if (message.msg == GUI_MSG_WINDOW_INIT)
  {
    ++initCount;
    if (g_wm)
      g_wm->windowActivated.push_back(m_id);
  }
  return true;
}

struct CGUIComponent
{
  CGUIWindowManager* wm = nullptr;
  CGUIInfoManager info;
  CGUIAudioManager audio;
  CGUIWindowManager& GetWindowManager() { return *wm; }
  CGUIInfoManager& GetInfoManager() { return info; }
  CGUIAudioManager& GetAudioManager() { return audio; }
};

struct CWindowTranslator
{
  static int TranslateWindow(const std::string& name)
  {
    if (name == "Home" || name == "home")
      return WINDOW_HOME;
    if (name == "Videos" || name == "videos")
      return WINDOW_VIDEO_NAV;
    if (name == "Settings" || name == "settings")
      return WINDOW_SETTINGS;
    return WINDOW_INVALID;
  }
};

struct CServiceBroker
{
  static CWinSystem* GetWinSystem()
  {
    static CWinSystem w;
    return &w;
  }
  static CGUIComponent* GetGUI()
  {
    static CGUIComponent g;
    return &g;
  }
  static CAppComponents& GetAppComponents()
  {
    static CAppComponents c;
    return c;
  }
};

// === PRODUCTION CODE UNDER TEST ===
__PRODUCTION_WM__
__PRODUCTION_BUILTIN__
// === END PRODUCTION CODE ===

static void SetupBaseWindows(CGUIWindowManager& wm, int startWindow)
{
  CServiceBroker::GetGUI()->wm = &wm;
  CServiceBroker::GetGUI()->audio.errorSounds = 0;
  wm.AddWin(std::make_shared<CGUIWindow>(WINDOW_HOME, false, false));
  wm.AddWin(std::make_shared<CGUIWindow>(WINDOW_VIDEO_NAV, false, false));
  wm.AddWin(std::make_shared<CGUIWindow>(WINDOW_SETTINGS, false, false));
  wm.AddWin(std::make_shared<CGUIWindow>(WINDOW_FULLSCREEN_VIDEO, false, false));
  wm.activeWindow = startWindow;
  wm.m_windowHistory = {startWindow};
}

int main()
{
  // 1. DialogVideoInfo open over Home -> ActivateWindow(Home) closes info without reloading Home.
  {
    CGUIWindowManager wm;
    SetupBaseWindows(wm, WINDOW_HOME);
    auto info = std::make_shared<CGUIDialog>(WINDOW_DIALOG_VIDEO_INFO, true, true);
    wm.OpenDialog(info);

    int rc = ActivateWindow<false>({"Home"});
    Check(rc == 0, "1: ActivateWindow(Home) over Home+VideoInfo must succeed");
    Check(info->closeCount == 1 && info->lastForceClose, "1: DialogVideoInfo must be force-closed");
    Check(!wm.HasModalDialog(true), "1: no modal dialogs left");
    Check(wm.GetActiveWindow() == WINDOW_HOME, "1: stays on Home");
    Check(wm.windowDeactivated.empty() && wm.windowActivated.empty(),
          "1: Home must not unload/reload when already active");
    Check(wm.dirtyMarks >= 1, "1: MarkDirty called after closing dialog over Home");
  }

  // 2. DialogVideoInfo open over Videos -> ActivateWindow(Home) closes info and activates Home.
  {
    CGUIWindowManager wm;
    SetupBaseWindows(wm, WINDOW_VIDEO_NAV);
    auto info = std::make_shared<CGUIDialog>(WINDOW_DIALOG_VIDEO_INFO, true, true);
    wm.OpenDialog(info);

    int rc = ActivateWindow<false>({"Home"});
    Check(rc == 0, "2: ActivateWindow(Home) over Videos+VideoInfo must succeed");
    Check(info->closeCount == 1 && info->lastForceClose, "2: DialogVideoInfo must be closed");
    Check(wm.GetActiveWindow() == WINDOW_HOME, "2: active window must switch to Home");
    Check(wm.windowDeactivated == std::vector<int>({WINDOW_VIDEO_NAV}), "2: Videos deactivated");
    Check(wm.windowActivated == std::vector<int>({WINDOW_HOME}), "2: Home activated");
  }

  // 3. Stacked [DialogVideoInfo, Custom_1114] over Home -> closes topmost first, no Home reload.
  {
    CGUIWindowManager wm;
    SetupBaseWindows(wm, WINDOW_HOME);
    auto info = std::make_shared<CGUIDialog>(WINDOW_DIALOG_VIDEO_INFO, true, true);
    auto custom = std::make_shared<CGUIDialog>(WINDOW_CUSTOM_1114, true, true);
    wm.OpenDialog(info);
    wm.OpenDialog(custom);

    int rc = ActivateWindow<false>({"Home"});
    Check(rc == 0, "3: stacked Home activate must succeed");
    Check(wm.closeOrder == std::vector<int>({WINDOW_CUSTOM_1114, WINDOW_DIALOG_VIDEO_INFO}),
          "3: must close topmost custom dialog before VideoInfo");
    Check(!wm.HasModalDialog(true), "3: stack empty");
    Check(wm.windowDeactivated.empty(), "3: Home not reloaded");
  }

  // 4. Stacked [DialogVideoInfo, Custom_1114] over Videos -> closes both and activates Home.
  {
    CGUIWindowManager wm;
    SetupBaseWindows(wm, WINDOW_VIDEO_NAV);
    auto info = std::make_shared<CGUIDialog>(WINDOW_DIALOG_VIDEO_INFO, true, true);
    auto custom = std::make_shared<CGUIDialog>(WINDOW_CUSTOM_1114, true, true);
    wm.OpenDialog(info);
    wm.OpenDialog(custom);

    int rc = ActivateWindow<false>({"Home"});
    Check(rc == 0, "4: stacked Videos->Home must succeed");
    Check(wm.closeOrder == std::vector<int>({WINDOW_CUSTOM_1114, WINDOW_DIALOG_VIDEO_INFO}),
          "4: topmost closed first");
    Check(wm.GetActiveWindow() == WINDOW_HOME, "4: Home activated");
  }

  // 5. Other dismissible dialogs (MusicInfo, SongInfo, PictureInfo, AddonInfo, ContextMenu, MusicOSD).
  for (int id : {WINDOW_DIALOG_MUSIC_INFO, WINDOW_DIALOG_SONG_INFO, WINDOW_DIALOG_PICTURE_INFO,
                 WINDOW_DIALOG_ADDON_INFO, WINDOW_DIALOG_CONTEXT_MENU, WINDOW_DIALOG_BUTTON_MENU,
                 WINDOW_DIALOG_MUSIC_OSD, WINDOW_DIALOG_VIDEO_OSD})
  {
    CGUIWindowManager wm;
    SetupBaseWindows(wm, WINDOW_VIDEO_NAV);
    auto dlg = std::make_shared<CGUIDialog>(id, true, true);
    wm.OpenDialog(dlg);

    ActivateWindow<false>({"Home"});
    Check(dlg->closeCount == 1, "5: dismissible dialog " + std::to_string(id) + " must close");
    Check(wm.GetActiveWindow() == WINDOW_HOME, "5: Home activated for " + std::to_string(id));
  }

  // 6. Blocking modal, picker, and settings dialogs MUST NOT be dismissed.
  for (int id : {WINDOW_DIALOG_YES_NO, WINDOW_DIALOG_OK, WINDOW_DIALOG_BUSY,
                 WINDOW_DIALOG_BUSY_NOCANCEL, WINDOW_DIALOG_PROGRESS, WINDOW_DIALOG_KEYBOARD,
                 WINDOW_DIALOG_NUMERIC, WINDOW_DIALOG_SELECT, WINDOW_DIALOG_FILE_BROWSER,
                 WINDOW_DIALOG_MEDIA_FILTER, WINDOW_DIALOG_VIDEO_OSD_SETTINGS,
                 WINDOW_DIALOG_AUDIO_OSD_SETTINGS, WINDOW_DIALOG_SUBTITLE_OSD_SETTINGS,
                 WINDOW_DIALOG_CMS_OSD_SETTINGS, WINDOW_DIALOG_VIS_SETTINGS,
                 WINDOW_DIALOG_VIS_PRESET_LIST, WINDOW_PYTHON_MODAL})
  {
    CGUIWindowManager wm;
    SetupBaseWindows(wm, WINDOW_VIDEO_NAV);
    auto dlg = std::make_shared<CGUIDialog>(id, true, true);
    wm.OpenDialog(dlg);

    ActivateWindow<false>({"Home"});
    Check(dlg->closeCount == 0, "6: blocking dialog " + std::to_string(id) + " must stay open");
    Check(wm.GetActiveWindow() == WINDOW_VIDEO_NAV, "6: must stay on Videos for " + std::to_string(id));
    Check(CServiceBroker::GetGUI()->audio.errorSounds == 1, "6: error sound played for " + std::to_string(id));
  }

  // 7. Mixed stack [DialogVideoInfo, DialogYesNo] -> all-or-nothing: neither closes, refused.
  {
    CGUIWindowManager wm;
    SetupBaseWindows(wm, WINDOW_VIDEO_NAV);
    auto info = std::make_shared<CGUIDialog>(WINDOW_DIALOG_VIDEO_INFO, true, true);
    auto yesno = std::make_shared<CGUIDialog>(WINDOW_DIALOG_YES_NO, true, true);
    wm.OpenDialog(info);
    wm.OpenDialog(yesno);

    ActivateWindow<false>({"Home"});
    Check(info->closeCount == 0 && yesno->closeCount == 0,
          "7: mixed stack must close nothing when blocking dialog is open");
    Check(wm.GetActiveWindow() == WINDOW_VIDEO_NAV, "7: window unchanged");
  }

  // 7b. Mixed stack [DialogYesNo, DialogVideoOSD] -> VideoOSD must NOT be closed by legacy branch.
  {
    CGUIWindowManager wm;
    SetupBaseWindows(wm, WINDOW_FULLSCREEN_VIDEO);
    auto yesno = std::make_shared<CGUIDialog>(WINDOW_DIALOG_YES_NO, true, true);
    auto osd = std::make_shared<CGUIDialog>(WINDOW_DIALOG_VIDEO_OSD, true, true);
    wm.OpenDialog(yesno);
    wm.OpenDialog(osd);

    ActivateWindow<false>({"Home"});
    Check(yesno->closeCount == 0 && osd->closeCount == 0,
          "7b: VideoOSD above blocking dialog must not close when Home is refused");
    Check(wm.GetActiveWindow() == WINDOW_FULLSCREEN_VIDEO, "7b: window unchanged");
  }

  // 8. Modeless notification alongside VideoInfo -> VideoInfo closes, notification stays open.
  {
    CGUIWindowManager wm;
    SetupBaseWindows(wm, WINDOW_VIDEO_NAV);
    auto info = std::make_shared<CGUIDialog>(WINDOW_DIALOG_VIDEO_INFO, true, true);
    auto toast = std::make_shared<CGUIDialog>(WINDOW_DIALOG_NOTIFICATION, true, false);
    wm.OpenDialog(info);
    wm.OpenDialog(toast);

    ActivateWindow<false>({"Home"});
    Check(info->closeCount == 1, "8: VideoInfo closed");
    Check(toast->closeCount == 0, "8: modeless toast stays open");
    Check(wm.GetActiveWindow() == WINDOW_HOME, "8: Home activated");
  }

  // 9. Already-closing blocking dialog alongside VideoInfo -> ignored like HasModalDialog(true).
  {
    CGUIWindowManager wm;
    SetupBaseWindows(wm, WINDOW_VIDEO_NAV);
    auto info = std::make_shared<CGUIDialog>(WINDOW_DIALOG_VIDEO_INFO, true, true);
    auto closingBusy = std::make_shared<CGUIDialog>(WINDOW_DIALOG_BUSY, true, true, true);
    wm.OpenDialog(info);
    wm.OpenDialog(closingBusy);

    ActivateWindow<false>({"Home"});
    Check(info->closeCount == 1, "9: VideoInfo closed");
    Check(closingBusy->closeCount == 0, "9: closing busy untouched");
    Check(wm.GetActiveWindow() == WINDOW_HOME, "9: Home activated");
  }

  // 10. Non-Home ActivateWindow(Settings) with VideoInfo open -> still refused!
  {
    CGUIWindowManager wm;
    SetupBaseWindows(wm, WINDOW_VIDEO_NAV);
    auto info = std::make_shared<CGUIDialog>(WINDOW_DIALOG_VIDEO_INFO, true, true);
    wm.OpenDialog(info);

    ActivateWindow<false>({"Settings"});
    Check(info->closeCount == 0, "10: non-Home activation must not close VideoInfo");
    Check(wm.GetActiveWindow() == WINDOW_VIDEO_NAV, "10: must remain on Videos");
  }

  // 11. Non-Home ActivateWindow(Settings) with VideoOSD topmost -> preserves commit 31cdf8bc07a.
  {
    CGUIWindowManager wm;
    SetupBaseWindows(wm, WINDOW_FULLSCREEN_VIDEO);
    auto osd = std::make_shared<CGUIDialog>(WINDOW_DIALOG_VIDEO_OSD, true, true);
    wm.OpenDialog(osd);

    ActivateWindow<false>({"Settings"});
    Check(osd->closeCount == 1, "11: VideoOSD still closes on non-Home activate");
    Check(wm.GetActiveWindow() == WINDOW_SETTINGS, "11: Settings activated");
  }

  // 12. ActivateWindow(Home) over Home with NO modal dialogs -> no-op (returns 1, no reload).
  {
    CGUIWindowManager wm;
    SetupBaseWindows(wm, WINDOW_HOME);

    int rc = ActivateWindow<false>({"Home"});
    Check(rc == 1, "12: Home->Home with no modal dialogs returns 1");
    Check(wm.windowDeactivated.empty() && wm.windowActivated.empty(), "12: Home not reloaded");
  }

  std::cout << "PASS: " << checks << " checks\n";
  return 0;
}
'''


def read_source(relpath, rev):
    if rev:
        return subprocess.check_output(
            ['git', 'show', f'{rev}:{relpath}'], cwd=ROOT, text=True
        )
    return (ROOT / relpath).read_text()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--baseline', action='store_true',
                        help=f'test baseline revision {BASELINE} instead of working tree')
    args = parser.parse_args()

    rev = BASELINE if args.baseline else None
    wm_source = read_source(WM_SOURCE, rev)
    builtin_source = read_source(BUILTIN_SOURCE, rev)

    wm_parts = []
    for sig in OPTIONAL_WM_SIGNATURES:
        if sig in wm_source:
            wm_parts.append(extract_method(wm_source, sig))
    for sig in WM_SIGNATURES:
        wm_parts.append(extract_method(wm_source, sig))

    builtin_parts = [extract_method(builtin_source, sig, include_template=True)
                     for sig in BUILTIN_SIGNATURES]

    cpp = (FIXTURE
           .replace('__PRODUCTION_WM__', '\n\n'.join(wm_parts))
           .replace('__PRODUCTION_BUILTIN__', '\n\n'.join(builtin_parts)))

    with tempfile.TemporaryDirectory() as tmp:
        src = Path(tmp) / 'test_home_activate.cpp'
        exe = Path(tmp) / 'test_home_activate'
        src.write_text(cpp)
        subprocess.run(
            ['g++', '-std=c++17', '-Wall', '-Wextra', '-Werror',
             '-fsanitize=address,undefined', str(src), '-o', str(exe)],
            check=True,
        )
        subprocess.run([str(exe)], check=True)


if __name__ == '__main__':
    main()
