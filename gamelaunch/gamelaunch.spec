Name:           gamelaunch
Version:        1.7.0
Release:        1%{?dist}
Summary:        Shared launcher for wine/Proton and native game packages
License:        0BSD
URL:            https://github.com/jm2/game-packages
Source0:        gamelaunch
Source1:        gamelaunch.conf.5.md
Source2:        LICENSE
BuildArch:      noarch

Requires:       bash
Requires:       coreutils
Requires:       findutils
Recommends:     umu-launcher
Suggests:       wine
# DXVK for the system wine backend (Proton ships its own), wherever x86 wine
# is installed. Not Fedora's wine-dxvk: it has no 32-bit DLLs, and its
# builtin DLLs can't be linked into a prefix, only switched for every prefix
# with alternatives.
Requires:       (dxvk-bin if wine-core(x86-64))

%description
gamelaunch runs the Windows and native games packaged in jm2/game-packages
from a per-game config in /usr/share/gamelaunch/games. Windows games run
through umu-launcher (Proton) when it is installed, or through system wine
with DXVK (dxvk-bin or the distribution's). Prefixes, saves and a writable
per-user copy of the game directory live under ~/.local/share/gamelaunch.

%prep
%setup -q -c -T
cp -p %{SOURCE0} %{SOURCE1} %{SOURCE2} .

%build

%install
install -Dm755 gamelaunch -t %{buildroot}%{_bindir}/
install -dm755 %{buildroot}%{_datadir}/gamelaunch/games %{buildroot}%{_sysconfdir}/gamelaunch/games

%files
%license LICENSE
%doc gamelaunch.conf.5.md
%{_bindir}/gamelaunch
%dir %{_datadir}/gamelaunch
%dir %{_datadir}/gamelaunch/games
%dir %{_sysconfdir}/gamelaunch
%dir %{_sysconfdir}/gamelaunch/games

%changelog
* Mon Dec 07 2026 John-Michael Mulesa <jmulesa@gmail.com> - 1.7.0-1
- Runs in macOS app bundles; nothing changes on Linux
- New config keys EXE_DIR and OVERLAY_DIR

* Fri Dec 04 2026 John-Michael Mulesa <jmulesa@gmail.com> - 1.6.1-1
- --version prints the package version (it printed the prefix setup version, 1)

* Fri Dec 04 2026 John-Michael Mulesa <jmulesa@gmail.com> - 1.6.0-1
- wine backend: DXVK per architecture from dxvk-bin, Debian's dxvk-wine64/32
  (missed before) or DXVK_DIR; Fedora's wine-dxvk when alternatives select it
- Warn, naming the package, when the game's architecture has no DXVK
- --info shows the DXVK in use for 64-bit and 32-bit programs
- 32-bit DXVK goes into system32 of win32 prefixes; links to a removed DXVK
  are replaced by Wine's own DLLs
- Requires dxvk-bin when wine-core(x86-64) is installed

* Fri Dec 04 2026 John-Michael Mulesa <jmulesa@gmail.com> - 1.5.0-1
- SETTINGS_DEFAULTS: settings written into a game's own per-user settings file
  before each start (e.g. a fixed LAN port), keeping a value the user chose

* Sat Nov 14 2026 John-Michael Mulesa <jmulesa@gmail.com> - 1.4.0-1
- GBE_STEAMCLIENT=1: gbe steamclient.so in ~/.steam for native games that
  link the Steam API statically

* Wed Nov 11 2026 John-Michael Mulesa <jmulesa@gmail.com> - 1.3.0-1
- Goldberg player name follows the host name (lower case) for games with
  steam_settings, unless the user set their own; GAMELAUNCH_NO_GBE_NAME=1 turns it off

* Wed Nov 11 2026 John-Michael Mulesa <jmulesa@gmail.com> - 1.2.0-2
- Project URL: the repository is now jm2/game-packages

* Sun Nov 08 2026 John-Michael Mulesa <jmulesa@gmail.com> - 1.2.0-1
- WINE_PRELOAD / WINE_PRELOAD_VARIANTS: LD_PRELOAD Linux libraries into Wine games

* Sat Nov 07 2026 John-Michael Mulesa <jmulesa@gmail.com> - 1.1.2-1
- xlln: use /opt/xlln (visible inside umu's container), fall back to /usr/lib/xlln

* Sat Nov 07 2026 John-Michael Mulesa <jmulesa@gmail.com> - 1.1.1-1
- wine: warn when Fedora's wine-dxvk is set to wined3d (no Vulkan at install time)

* Fri Nov 06 2026 John-Michael Mulesa <jmulesa@gmail.com> - 1.1.0-1
- GAME_DIR=@prefix and BOOTSTRAP_URL: self-updating clients installed into the prefix
- umu: judge prefix creation by the prefix, not umu-run's exit status

* Wed Nov 04 2026 John-Michael Mulesa <jmulesa@gmail.com> - 1.0.2-1
- WINE_USER=hostname and GAMELAUNCH_USER: run a Wine game under a chosen Windows username

* Tue Nov 03 2026 John-Michael Mulesa <jmulesa@gmail.com> - 1.0.1-1
- Suppress the wine-mono/gecko prompts when creating a wine-backend prefix
- x86 emulation on aarch64 (FEX/box64, muvm on 16K-page systems)

* Mon Nov 02 2026 John-Michael Mulesa <jmulesa@gmail.com> - 1.0.0-1
- Initial package
