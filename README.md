# QuestLHSync-Linux

> **This is a Linux-focused fork of [CreoleVR/QuestLHSync](https://github.com/CreoleVR/QuestLHSync).** It takes the
> upstream Linux port (the `linux-support` branch) at upstream 1.28 and adds fixes that aren't upstream yet. Windows
> users should use [upstream](https://github.com/CreoleVR/QuestLHSync); the headset parts (Quest Magisk module, Steam
> Frame package) are unchanged here, so take those from
> [upstream's releases](https://github.com/CreoleVR/QuestLHSync/releases). See
> [What this fork changes](#what-this-fork-changes) and [Credits](#credits).


Lighthouse trackers, controllers and base stations aligned to a Quest's or a
Steam Frame's own tracking, with nothing mounted on the headset. The headset's
tracking cameras see the laser flashes of SteamVR base stations, and
QuestLHSync uses them to keep the lighthouse space lined up with the
headset's while you play. No SpaceCalibrator, no tracker strapped to your head.

It has two parts: a **headset part**, which serves what the cameras see on your
local network (a Magisk module on a Quest, a user service and a small SteamVR
driver on a Steam Frame), and a **SteamVR driver** for the PC, which solves the
alignment, applies it to every lighthouse device and adds a page to the SteamVR
dashboard.

Steam Frame and Linux support is by [@NotZoeyDev](https://github.com/NotZoeyDev).

Galaxy XR support is by [@stearnsbq](https://github.com/stearnsbq), with the
[questlhsync-galaxy-xr](https://github.com/stearnsbq/questlhsync-galaxy-xr)
headset module.

![The QuestLHSync dashboard page](docs/dashboard.png)

## Requirements

- A **Quest Pro, Quest 3 or Quest 3S**, rooted with
  [Magisk](https://github.com/topjohnwu/Magisk).
- Or a **Steam Frame**. No root, no developer password: everything installs as
  your user.
- **SteamVR base stations**, 1.0 or 2.0.
- **Windows with SteamVR**, with the headset streamed by anything: Steam Link,
  Link, Air Link, Virtual Desktop, ALVR, CreoleCast...
- Or **Linux with SteamVR or WiVRn**, with the headset streamed by anything that
  works on Linux (Steam Link, WiVRn...).
- The PC and the headset on the **same local network**.
- At least **one lighthouse device switched on** (a tracker or an Index
  controller). SteamVR only shows base stations while one is on.

## Install

Each device has its own file in
[Releases](https://github.com/CreoleVR/QuestLHSync/releases).

1. **Headset:**
   - **Quest:** install `QuestLHSync-quest-module-<version>.zip` in the Magisk
     app (**Modules > Install from storage**) and reboot. Or over adb:

     ```
     adb push QuestLHSync-quest-module-<version>.zip /sdcard/Download/
     adb shell su -c "magisk --install-module /sdcard/Download/QuestLHSync-quest-module-<version>.zip"
     adb reboot
     ```

   - **Steam Frame:** in Desktop Mode, open `QuestLHSync-frame-installer.flatpak`
     in Discover, then start **QuestLHSync Installer** and click **Install**. Or
     copy `QuestLHSync-frame-module-<version>.tar.gz` to the Frame and, in a
     terminal on it or over ssh:

     ```
     tar xzf QuestLHSync-frame-module-<version>.tar.gz
     QuestLHSync-frame/install.sh
     ```

     Either way, SteamVR on the headset restarts once to load its driver.

2. **PC:** run `QuestLHSync-steamvr-installer.exe`. It downloads the latest
   release, installs the driver to `%LOCALAPPDATA%\QuestLHSync\questlhsync`,
   registers it with SteamVR (in place of a copy you registered by hand) and
   offers an update whenever a newer release is out. It closes SteamVR if it's
   running.

   Or by hand: extract the `questlhsync` folder from
   `QuestLHSync-steamvr-<version>.zip` somewhere permanent and, with SteamVR
   closed, register it:

   ```
   "C:\Program Files (x86)\Steam\steamapps\common\SteamVR\bin\win64\vrpathreg.exe" adddriver "C:\path\to\questlhsync"
   ```

3. Turn off SpaceCalibrator, OpenVR-SpaceSync or anything else that moves
   lighthouse devices. Two tools correcting the same devices fight each other.

### Linux

From a checkout of this fork, `./install-linux.sh steamvr` or `./install-linux.sh wivrn` builds and installs
everything for your user (no root): see [What this fork changes](#what-this-fork-changes). Or pick an AppImage by
what runs your VR:

- **WiVRn or Monado:** run `QuestLHSync-wivrn.AppImage` from the
  [Releases](https://github.com/CreoleVR/QuestLHSync/releases). That is all you need on the PC: no installer, no
  SteamVR driver. See [WiVRn / Monado](#wivrn--monado-linux) below.
- **SteamVR:** run `QuestLHSync-steamvr-installer.AppImage`. It is strictly for SteamVR users: it installs the
  SteamVR driver and registers it with SteamVR, which WiVRn and Monado don't use.

## Use

Start SteamVR as usual. QuestLHSync finds the headset by itself. Its page is in
the SteamVR dashboard, with a copy on the desktop.

The first time, look around so the cameras catch both base stations (the
Frame uses only its two upper cameras: the lower pair looks at the floor, not
at the base stations). It locks within about half a minute,
and after that starts from the saved alignment. Wear a tracker or hold a
controller meanwhile: when two base stations could be either way round, the
devices you wear or hold decide.

With three base stations, glance at the third one too. QuestLHSync's reference
frame keeps whatever tilt SteamVR's lighthouse space had when it was first
seen, and with two base stations in view a tilt of 1.5° puts trackers on the
floor 15 cm to the side. Once the cameras have seen three base stations well
enough to tell, QuestLHSync levels the reference frame with the headset's
gravity and keeps the level in `stations.json`. With two, the lighthouse
controllers' and trackers' accelerometers level it as they move about.

- **Pause corrections** holds lighthouse devices where they are.
- **Record session** saves what the driver receives to a file, for bug reports.
- **Force recalibrate** drops everything learned about the alignment and starts
  over, for when it sits stuck on a wrong fit. It clears the sightings, the fit,
  the headset's saved alignment and pose timing, and an automatic reference frame
  (`stations.json`: pinned again from SteamVR's base stations, its level found
  again). Lighthouse devices go back to SteamVR's own places until the cameras
  have found the base stations again. A reference frame you measured yourself
  stays.

What a headset's cameras have seen is kept per headset, in
`%LOCALAPPDATA%\QuestLHSync\headsets\<model>-<id>\state.json` (the id is a hash
of its serial number), so switching between headsets doesn't seed one with the
other's alignment or pose timing. The `state.json` of earlier versions moves to
the first headset that connects. `stations.json`, the reference frame of your
base stations, is shared by all headsets.

## Settings

Optional, in `steamvr.vrsettings` under `"driver_questlhsync"`:

| Key | Default | |
|---|---|---|
| `enable` | `true` | `false` turns QuestLHSync off |
| `host` | `""` | The headset's IP address(es), comma-separated, for networks that drop broadcasts |
| `headset` | `""` | A headset serial to prefer when several answer |
| `anyHmd` | `false` | Use SteamVR's headset even when it isn't named a Quest Pro, 3, 3S or Steam Frame |
| `record` | `false` | Record every session (same as the button) |
| `gravity` | `true` | `false` turns levelling by the lighthouse devices' accelerometers off |
| `steadyStations` | `true` | `false` lets SteamVR move base stations by each new measurement instead of their average |

With a wired headset (SteamVR's headset is a lighthouse one, or tracked by a driver that isn't a streamer's: Index, Vive, Windows Mixed Reality, ...), QuestLHSync switches itself off: no corrections, no levelling, no base station averaging, and the dashboard closes. `anyHmd` keeps it on for a headset it wouldn't otherwise accept (never a lighthouse one).

## Troubleshooting

- **"Looking for the headset":** the headset must be awake and on the same
  network. If your router drops broadcasts, set `host`.
- **"No camera frames":** the cameras only run while the headset tracks. Put it
  on. If it stays there, check `%LOCALAPPDATA%\QuestLHSync\questlhsync.log`:
  a `no camera buffers found` line means the headset part doesn't know this
  headset or OS build yet. Please open an issue with that line. On the Frame, a
  "questlhsync_frame SteamVR driver isn't running" line means SteamVR on the
  headset hasn't restarted since the install:
  `systemctl --user restart steamvr.service`.
- **"Waiting for base stations":** switch on a tracker or controller.
- **"Finding the base stations" for a long time:** face each base station for a
  few seconds.

## Privacy and security

The PC side writes only to `%LOCALAPPDATA%\QuestLHSync` and only talks to the
headset. The headset part answers anyone on the local network without
authentication. It sends bright-spot positions (never images), the camera
calibration, and the headset's serial number, model and firmware. Use it on a
network you trust. It only reads the cameras while a PC is connected, and
patches nothing on disk. On the Frame, `lhsyncd` logs to the user journal
(`journalctl --user -u questlhsync`).

## WiVRn / Monado (Linux)

WiVRn and Monado have no SteamVR host to hook, so `questlhsync-xr` is a desktop app that does the same job from
outside: it shows the same dashboard page in a window, uses the same headset link and solver, reads the headset's and
the lighthouse devices' poses over OpenXR (`XR_MNDX_xdev_space`, a headless session, as `motoc` does) and the base
stations from SteamVR's `lighthousedb.json`, and applies the result as the lighthouse devices' tracking origin offset
through libmonado. It needs WiVRn or Monado 25.0 or newer with SteamVR tracked devices enabled (not the WiVRn
Flatpak, which can't use the lighthouse driver), SteamVR installed (not required to be running), and the OpenXR loader.
Both the loader and libmonado are found at runtime: libmonado from the active runtime manifest's `MND_libmonado_path`.

`./build.sh --wivrn` builds `out/questlhsync-xr` and packs it, SDL2 and a font into
`out/QuestLHSync-wivrn.AppImage`. Start lighthouse devices before the headset connects (WiVRn discovers them
once), start the app, then connect the headset: the app waits for it. The page's buttons pause the corrections,
record a session and force a recalibration. `qlhs-ctl` (`src/tools/qlhs_ctl.py`) shows the status and sends the same
commands from a terminal, with or without the window. `--host IP` and `--headset SERIAL` as in the driver's settings; `--no-window` runs without the
window; `--dump` lists the devices, their tracking origins and poses without solving. State and the log are in
`~/.local/share/QuestLHSync` (`questlhsync-xr.log`). No base station averaging or gravity levelling yet.

## Uninstall

- **Quest:** remove the module in the Magisk app and reboot.
- **Steam Frame:** click **Uninstall** in QuestLHSync Installer, or run
  `QuestLHSync-frame/uninstall.sh` on the headset.
- **PC:** with SteamVR closed, click **Uninstall** in the installer, or run
  `vrpathreg removedriver "C:\path\to\questlhsync"` and delete
  `%LOCALAPPDATA%\QuestLHSync`.

## Building

Visual Studio 2022 with C++, the Android NDK, [Zig](https://ziglang.org) and
Python 3:

```
build.bat                        SteamVR driver + dashboard app (SteamVR closed) + out\QuestLHSync-Installer.exe
build.bat installer              only the installer
python magisk\build_module.py    Quest module (Magisk), into out\
python frame\build.py            Steam Frame package, into out\
python release.py                the release files, into out\release-<version>\
python install.py                register driver\questlhsync with SteamVR
python install.py headset        install the module over adb, no reboot
```

On Linux (x86-64) everything builds through `./build.sh`, which runs the scripts in `scripts/`:

```
./build.sh                  the SteamVR driver and its dashboard app (same as --driver)
./build.sh --installer      out/QuestLHSync-steamvr-installer.AppImage (builds the driver first)
./build.sh --wivrn          out/questlhsync-xr and out/QuestLHSync-wivrn.AppImage
./build.sh --all            the three above, with the driver built once (flags combine: ./build.sh --installer --wivrn)
./build.sh --frame          the Steam Frame's driver and installer (run it on the Steam Frame, see below)
```

For SteamVR (in Valve's sniper container), `./build.sh` builds the driver
(`driver/questlhsync/bin/linux64/driver_questlhsync.so`) and the dashboard app (`QuestLHSync`, with
`libopenvr_api.so`, next to it) in Valve's sniper SDK image with docker or podman (`QLHS_HOST_BUILD=1` uses the
host compiler instead). With SteamVR closed, `python3 install.py` registers `driver/questlhsync` with SteamVR, and
`"activateMultipleDrivers": true` must be set under `"steamvr"` in `steamvr.vrsettings`. The data folder is
`~/.local/share/QuestLHSync`. The driver starts the dashboard app, which draws the page in software (it needs a
Liberation, DejaVu or Noto Sans font on the system); it also shows the page in a desktop window (SDL2). 
Gravity levelling reads the lighthouse receivers' hidraw nodes, which needs Valve's udev rules (Steam installs them).

`./build.sh --installer` builds `out/QuestLHSync-steamvr-installer.AppImage` (builds the driver first). It
runs on any x86-64 distro with glibc 2.31+, FUSE (or `--appimage-extract-and-run`), libcurl and a display, and
installs to `~/.local/share/QuestLHSync/questlhsync`. Like the Windows installer it downloads the latest release's
`QuestLHSync-linux-module-<version>.zip` (`release.py` builds it from `./build.sh`'s output) and offers an update
when a newer release is out. It also carries the driver, the dashboard app, SDL2 and a font, and installs those when
GitHub isn't reachable. Installing stops SteamVR, replaces the driver folder, registers it with `vrpathreg`,
sets `activateMultipleDrivers`, and unregisters other QuestLHSync copies (a source checkout).
Without a display, `--install`, `--uninstall` and `--status` do the same from a terminal.

`./build.sh --frame` builds the Steam Frame's package (`out/QuestLHSync-frame-<version>.tar.gz`: `lhsyncd` and the
`questlhsync_frame` SteamVR driver, by `frame/build.py`) and its installer app
(`out/QuestLHSync-frame-installer-<version>.flatpak`, by `frame/installer/build.py`). **Run it on the Steam Frame
itself, or another arm64 Linux:** both build for the machine they run on, so `--frame` refuses to run anywhere else
(it isn't part of `--all`). The Frame's own `cc` and `c++` are used; the Flatpak needs flatpak-builder and the GNOME
SDK: `flatpak install --user flathub org.flatpak.Builder org.gnome.Sdk//50`. From another machine, Zig can
cross-compile the package alone (`python3 frame/build.py`, with `zig` on PATH or `ZIG` set to it); the Flatpak can't
be built that way. `release.py` adds the Flatpak to the release files as `QuestLHSync-frame-installer.flatpak` when
it's in `out/`.

`lhsyncd`'s core (`src/headset/lhsyncd.c`) is shared by both headsets; each adds
its own side behind `src/headset/headset.h` (`magisk/src/quest.c`,
`frame/src/frame.c`).

## What this fork changes

On top of upstream 1.28 and its Linux port:

- **Worn trackers decide the alignment.** Acquisition rules out fits that put your worn or held lighthouse devices
  far from your head, or turned against how they move with it. It fixes wrong locks 57-96° off with two base stations
  in view (Steam Frame and Quest, SteamVR and WiVRn alike). By
  [@InconsolableCellist](https://github.com/InconsolableCellist), from
  [CreoleVR/QuestLHSync#48](https://github.com/CreoleVR/QuestLHSync/pull/48), where the replay results and thresholds
  are documented.
- **`qlhs-ctl`, the status and commands from a terminal** (`watch`, `state`, `pause`, `resume`, `record-on`,
  `record-off`, `recalibrate`). By [@InconsolableCellist](https://github.com/InconsolableCellist), from their Linux
  driver in [CreoleVR/QuestLHSync#65](https://github.com/CreoleVR/QuestLHSync/pull/65), adapted here to this port's
  status files. It works with the SteamVR driver and with `questlhsync-xr`.
- **questlhsync-xr (WiVRn/Monado) fixes:** Force recalibrate did nothing (the button's command wasn't handled), and
  the app now publishes its status (`status-xr.shm`) and takes commands from `qlhs-ctl`.
- **Builds:** rootless podman works (`--userns=keep-id`, by [@AgenB](https://github.com/AgenB) from
  [#44](https://github.com/CreoleVR/QuestLHSync/pull/44)). Podman is used when docker is installed but its daemon
  doesn't answer you; `QLHS_ENGINE` picks one.
- **`install-linux.sh`**: builds from the checkout and installs for your user. `steamvr` installs the driver through
  the installer AppImage (headless) and refuses while SteamVR is running rather than stopping it. `wivrn` installs
  the AppImage, an app-menu entry and a `questlhsync-xr` user service (not enabled). `uninstall` undoes it and keeps
  your data.
- The SteamVR installer AppImage takes updates from **this fork's releases**, not upstream's, so an upstream Linux
  package can't replace these changes.

The data folder is the same as upstream's (`~/.local/share/QuestLHSync`), so moving between this fork and upstream
keeps your alignment.

## Credits

QuestLHSync is by [@CreoleVR](https://github.com/CreoleVR). This fork is maintained by
[@EroJasper](https://github.com/EroJasper) and builds on the work of:

- [@NotZoeyDev](https://github.com/NotZoeyDev) (Zoey): Steam Frame support and the whole Linux port: the driver, the
  dashboard app, the SteamVR installer AppImage and `questlhsync-xr` for WiVRn/Monado.
- [@Cooper-VR](https://github.com/Cooper-VR): the Linux port brought up to 1.28
  ([#94](https://github.com/CreoleVR/QuestLHSync/pull/94)), the base of this fork.
- [@InconsolableCellist](https://github.com/InconsolableCellist): the worn-tracker alignment checks and `qlhs_ctl.py`
  (above); upstream also has their multi-headset selection, Steam Frame dim dots and all-but-best scoring.
- [@stearnsbq](https://github.com/stearnsbq): Galaxy XR support.
- [@AgenB](https://github.com/AgenB): the rootless podman build fix.
- Everyone else in the history: [@sw2719](https://github.com/sw2719), [@yaseen420](https://github.com/yaseen420),
  and the other upstream contributors listed by `git shortlog -sn`.

## License

MIT, see [LICENSE](LICENSE). Third-party code is listed in
[THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).

QuestLHSync is not affiliated with Meta or Valve. Meta Quest is a trademark of
Meta Platforms, Inc.; Steam Frame and SteamVR are trademarks of Valve
Corporation. Rooting a headset and running code inside its system services is
at your own risk.
