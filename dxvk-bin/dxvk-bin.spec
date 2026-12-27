# Prebuilt Windows DLLs: nothing to strip, no debuginfo.
%global debug_package %{nil}
%global __strip /bin/true

%global upstream_version 3.2.1

Name:           dxvk-bin
Version:        3.2.1
Release:        1%{?dist}
Summary:        Vulkan-based Direct3D 8/9/10/11 for Wine (upstream's prebuilt DLLs)
License:        Zlib
URL:            https://github.com/doitsujin/dxvk
Source0:        %{url}/releases/download/v%{upstream_version}/dxvk-%{upstream_version}.tar.gz
Source1:        https://raw.githubusercontent.com/doitsujin/dxvk/v%{upstream_version}/LICENSE#/LICENSE-%{version}
Source2:        setup_dxvk.sh
Source3:        install.sh
BuildArch:      noarch

Requires:       vulkan-loader

%description
Upstream's release build of DXVK, which implements Direct3D 8, 9, 10 and 11
on Vulkan for Wine, with 64-bit and 32-bit DLLs in /usr/share/dxvk.
gamelaunch links them into the prefixes of its system wine backend
(umu/Proton ships its own DXVK); Fedora's wine-dxvk has no 32-bit DLLs and
switches Wine's own DLLs for every prefix. setup_dxvk installs DXVK into
any other Wine prefix.

%prep
%setup -q -n dxvk-%{upstream_version}
cp -p %{SOURCE1} LICENSE

%build

%install
sh %{SOURCE3} . %{SOURCE2} %{buildroot}

%files
%license LICENSE
%{_bindir}/setup_dxvk
%{_datadir}/dxvk/

%changelog
* Sun Dec 27 2026 John-Michael Mulesa <jmulesa@gmail.com> - 3.2.1-1
- Update to DXVK 3.2.1

* Fri Dec 04 2026 John-Michael Mulesa <jmulesa@gmail.com> - 3.2.0-1
- Initial package of DXVK 3.2 (upstream's release build), backported from the
  AUR's dxvk-bin
