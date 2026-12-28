# Prebuilt upstream binaries: nothing to strip or extract debuginfo from.
%global debug_package %{nil}
%global __strip /bin/true
%global _build_id_links none

Name:           nodewright-bin
Version:        0.1.5
Release:        1%{?dist}
Summary:        Real-time territory game on a lattice (prebuilt binary)
License:        GPL-3.0-or-later
URL:            https://github.com/jm2/nodewright
# Upstream's release RPMs; only the build architecture's one is unpacked.
Source0:        %{url}/releases/download/v%{version}/nodewright-x86_64.rpm#/nodewright-%{version}-x86_64.rpm
Source1:        %{url}/releases/download/v%{version}/nodewright-aarch64.rpm#/nodewright-%{version}-aarch64.rpm
Source2:        install.sh
Source3:        README.md

ExclusiveArch:  x86_64 aarch64

BuildRequires:  desktop-file-utils
BuildRequires:  libappstream-glib
BuildRequires:  rpm
BuildRequires:  tar

Requires:       hicolor-icon-theme
Requires:       libxkbcommon
Requires:       (vulkan-loader or mesa-libEGL)
# Loaded at run time for Vulkan/Wayland/X11 sessions.
Recommends:     libX11
Recommends:     libX11-xcb
Recommends:     libXcursor
Recommends:     libXi
Recommends:     libXrandr
Recommends:     libwayland-egl
Recommends:     libxkbcommon-x11
Recommends:     mesa-vulkan-drivers

Provides:       nodewright = %{version}-%{release}
Conflicts:      nodewright

%description
Nodewright is an open-source real-time territory game on a lattice: grow a
network of nodes, close loops to claim cells, and field drones to power,
defend and break territory. Play against the AI or over the LAN; includes
nodewright-server for headless hosting.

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
desktop-file-validate %{buildroot}%{_datadir}/applications/io.github.jm2.Nodewright.desktop
appstream-util validate-relax --nonet %{buildroot}%{_metainfodir}/io.github.jm2.Nodewright.metainfo.xml


%files
%license %{_defaultlicensedir}/%{name}/
%{_docdir}/%{name}/
%{_bindir}/nodewright
%{_bindir}/nodewright-server
%{_datadir}/applications/io.github.jm2.Nodewright.desktop
%{_metainfodir}/io.github.jm2.Nodewright.metainfo.xml
%{_datadir}/icons/hicolor/*/apps/io.github.jm2.Nodewright.png
%{_datadir}/icons/hicolor/scalable/apps/io.github.jm2.Nodewright.svg


%changelog
* Mon Dec 28 2026 John-Michael Mulesa <jmulesa@gmail.com> - 0.1.5-1
- Update to Nodewright 0.1.5

* Sun Dec 27 2026 John-Michael Mulesa <jmulesa@gmail.com> - 0.1.3-1
- Update to Nodewright 0.1.3

* Sun Dec 27 2026 John-Michael Mulesa <jmulesa@gmail.com> - 0.1.2-1
- Initial package of Nodewright 0.1.2 (repackages upstream's release RPMs)
