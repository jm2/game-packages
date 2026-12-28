# Prebuilt upstream binaries: nothing to strip or extract debuginfo from.
%global debug_package %{nil}
%global __strip /bin/true
%global _build_id_links none

Name:           wakeline-bin
Version:        0.1.5
Release:        1%{?dist}
Summary:        Arena racing on a grid of light, over the LAN (prebuilt binary)
License:        GPL-3.0-or-later
URL:            https://github.com/jm2/wakeline
# Upstream's release RPMs; only the build architecture's one is unpacked.
Source0:        %{url}/releases/download/v%{version}/wakeline-x86_64.rpm#/wakeline-%{version}-x86_64.rpm
Source1:        %{url}/releases/download/v%{version}/wakeline-aarch64.rpm#/wakeline-%{version}-aarch64.rpm
Source2:        install.sh
Source3:        README.md

ExclusiveArch:  x86_64 aarch64

BuildRequires:  desktop-file-utils
BuildRequires:  libappstream-glib
BuildRequires:  rpm
BuildRequires:  tar

Requires:       hicolor-icon-theme
Requires:       libxkbcommon
Requires:       vulkan-loader
# Loaded at run time for Vulkan and X11 sessions.
Recommends:     libX11-xcb
Recommends:     libXcursor
Recommends:     libXi
Recommends:     libxkbcommon-x11
Recommends:     mesa-vulkan-drivers

Provides:       wakeline = %{version}-%{release}
Conflicts:      wakeline

%description
Wakeline is an open-source arena racing game: every rider leaves a wall of
light behind it, turns at right angles, speeds up by riding close to walls,
and is out when it hits one. Play against bots or host and join games over
the LAN; includes wakeline-server for headless hosting.

This package repackages upstream's release RPM.


%prep
%setup -q -c -T
mkdir root
%ifarch x86_64
rpm2archive -n %{SOURCE0} | tar -xf - -C root
%endif
%ifarch aarch64
rpm2archive -n %{SOURCE1} | tar -xf - -C root
%endif
cp -p %{SOURCE2} %{SOURCE3} .


%build
# Prebuilt binaries; nothing to build.


%install
sh ./install.sh root %{buildroot} %{_docdir}/%{name} %{_defaultlicensedir}/%{name}


%check
desktop-file-validate %{buildroot}%{_datadir}/applications/io.github.jm2.Wakeline.desktop
appstream-util validate-relax --nonet %{buildroot}%{_metainfodir}/io.github.jm2.Wakeline.metainfo.xml


%files
%license %{_defaultlicensedir}/%{name}/
%{_docdir}/%{name}/
%{_bindir}/wakeline
%{_bindir}/wakeline-server
%{_datadir}/applications/io.github.jm2.Wakeline.desktop
%{_metainfodir}/io.github.jm2.Wakeline.metainfo.xml
%{_datadir}/icons/hicolor/*/apps/io.github.jm2.Wakeline.png
%{_datadir}/icons/hicolor/scalable/apps/io.github.jm2.Wakeline.svg


%changelog
* Mon Dec 28 2026 John-Michael Mulesa <jmulesa@gmail.com> - 0.1.5-1
- Update to Wakeline 0.1.5

* Sun Dec 27 2026 John-Michael Mulesa <jmulesa@gmail.com> - 0.1.3-1
- Update to Wakeline 0.1.3

* Sun Dec 27 2026 John-Michael Mulesa <jmulesa@gmail.com> - 0.1.2-1
- Initial package of Wakeline 0.1.2 (repackages upstream's release RPMs)
