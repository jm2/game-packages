%global mod xatrix

Name:           yamagi-quake2-%{mod}
Version:        2.18
Release:        1%{?dist}
Summary:        Quake II Mission Pack 1 (The Reckoning) for Yamagi Quake II
License:        GPL-2.0-or-later
URL:            https://www.yamagi.org/quake2/
Source0:        https://deponie.yamagi.org/quake2/quake2-%{mod}-%{version}.tar.xz
Source1:        install.sh
Source2:        yamagi-quake2-%{mod}.sh
Source3:        yamagi-quake2-%{mod}.desktop
Source4:        README.md

ExclusiveArch:  x86_64 aarch64

BuildRequires:  desktop-file-utils
BuildRequires:  gcc
BuildRequires:  make

Requires:       yamagi-quake2

%description
The game library for Quake II Mission Pack 1 (The Reckoning), for the
Yamagi Quake II engine. The game data is read from
/usr/share/games/quake2/%{mod} (quake2-data-gog or quake2-data-steam).


%prep
%autosetup -n quake2-%{mod}-%{version}
cp -p %{SOURCE1} %{SOURCE2} %{SOURCE3} %{SOURCE4} .


%build
%set_build_flags
sh ./install.sh build .


%install
sh ./install.sh install . %{buildroot} %{name} %{buildroot}%{_licensedir}/%{name}


%check
desktop-file-validate %{buildroot}%{_datadir}/applications/yamagi-quake2-%{mod}.desktop


%files
%{_licensedir}/%{name}/
%{_docdir}/%{name}/
%dir %{_prefix}/lib/yamagi-quake2/%{mod}
%{_prefix}/lib/yamagi-quake2/%{mod}/game.so
%{_prefix}/lib/yamagi-quake2/%{mod}/maps/
%{_bindir}/yamagi-quake2-%{mod}
%{_datadir}/applications/yamagi-quake2-%{mod}.desktop


%changelog
* Sun Dec 27 2026 John-Michael Mulesa <jmulesa@gmail.com> - 2.18-1
- Update to Yamagi Quake II Xatrix 2.18

* Sun Nov 29 2026 John-Michael Mulesa <jmulesa@gmail.com> - 2.17-2
- Repacked without set-group-ID bits on its directories, which make dnf refuse to install packages that share one beside it

* Fri Nov 06 2026 John-Michael Mulesa <jmulesa@gmail.com> - 2.17-1
- Initial RPM package
