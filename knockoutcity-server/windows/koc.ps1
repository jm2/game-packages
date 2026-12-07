# koc.ps1 - Knockout City Private Server Edition launcher for Windows
# (jm2/game-packages knockoutcity-server; the Windows port of koc).
#
#   koc.ps1 [client] [--host | --join ADDR[:PORT] | --scan] [options] [game args]
#   koc.ps1 server [options]
#
# The server is Velan's KnockoutCityServer.exe with its own PostgreSQL and
# Redis (database in %LOCALAPPDATA%\KnockoutCityServer\vonline_postgresql,
# logs in %LOCALAPPDATA%\KnockoutCityServer\logs). While it runs, the server
# is announced on the LAN (UDP broadcast, port 23599) exactly as the Linux koc
# does it, so Windows and Linux servers and clients list each other.
#
# Client modes (default: ask, with a menu in the console):
#   --host           start a local server, then play on it
#   --join ADDR      join a server (host[:port], default port 23600)
#   --scan           list servers announced on the LAN and exit
# Options (client and server):
#   --name NAME      player name (default: computer name; saved)
#   --secret S       server password (saved)
# Server options:
#   --port P         backend TCP port (default 23600; game UDP P..P+99)
#   --max-players N  refuse logins beyond N players
#   --no-announce    do not announce the server on the LAN
# PowerShell spellings work too: -Server, -Host, -Join, -Scan, -Name, -Secret,
# -Port, -MaxPlayers, -NoAnnounce.
#
# Settings: %APPDATA%\knockoutcity\launcher.conf (same format as on Linux)
# The game: %ProgramFiles%\Games\knockoutcity\KnockoutCity.exe (knockoutcity-steam)

# Windows PowerShell 5.1 reads scripts without a BOM in the ANSI code page:
# keep this file ASCII.
Set-StrictMode -Version 2.0
$ErrorActionPreference = 'Stop'

$AnnouncePort = 23599
$OnWindows = $env:OS -eq 'Windows_NT'
$ConfDir = Join-Path $env:APPDATA 'knockoutcity'
$Conf = Join-Path $ConfDir 'launcher.conf'
$StateDir = Join-Path $env:LOCALAPPDATA 'knockoutcity'
$ServerLogs = [IO.Path]::Combine($env:LOCALAPPDATA, 'KnockoutCityServer', 'logs')
$ServerDir = Join-Path $PSScriptRoot 'KnockoutCityServer'
$ServerExe = Join-Path $ServerDir 'KnockoutCityServer.exe'
# Where googet puts knockoutcity-steam (<ProgramFiles>/Games/knockoutcity),
# also from a 32-bit PowerShell.
$ProgramDir = if ($env:ProgramW6432) { $env:ProgramW6432 } else { $env:ProgramFiles }
$ClientExe = [IO.Path]::Combine($ProgramDir, 'Games', 'knockoutcity', 'KnockoutCity.exe')

$script:Pause = $false     # --pause (Start Menu shortcuts): keep errors on screen
$script:LogFile = ''       # --log FILE (host mode's server): copy messages there

function Write-KocMessage([string]$Text) {
    $line = "knockoutcity: $Text"
    [Console]::Error.WriteLine($line)
    if ($script:LogFile) { [IO.File]::AppendAllText($script:LogFile, "$line`r`n") }
}

function Wait-KocClose {
    if ($script:Pause) {
        [Console]::Error.Write('Press Enter to close this window.')
        [void][Console]::ReadLine()
    }
}

function Exit-Koc([string]$Text) {
    Write-KocMessage $Text
    Wait-KocClose
    exit 1
}

# ------------------------------------------------------------- settings ----
$script:Name = ''
$script:Secret = ''

function Read-KocConf {
    if (-not (Test-Path -LiteralPath $Conf -PathType Leaf)) { return }
    foreach ($l in [IO.File]::ReadAllLines($Conf)) {
        $k, $v = $l -split '=', 2
        if ($null -eq $v) { continue }
        if ($k -ceq 'NAME') { $script:Name = $v }
        elseif ($k -ceq 'SECRET') { $script:Secret = $v }
    }
}

function Save-KocConf {
    [void](New-Item -ItemType Directory -Force -Path $ConfDir)
    # The Linux format: LF line ends, UTF-8 without a BOM.
    [IO.File]::WriteAllText("$Conf.tmp", "NAME=$($script:Name)`nSECRET=$($script:Secret)`n",
                            (New-Object Text.UTF8Encoding $false))
    Move-Item -LiteralPath "$Conf.tmp" -Destination $Conf -Force
}

function ConvertTo-KocName([string]$Text) {
    # koc's sanitize: ASCII letters, digits, '.', '_' and '-', at most 20.
    $s = $Text -creplace '[^A-Za-z0-9._-]', ''
    if ($s.Length -gt 20) { $s = $s.Substring(0, 20) }
    $s
}

function Get-KocDefaultName {
    # The DNS host name (COMPUTERNAME is cut to 15 characters and upper case),
    # without its domain, in lower case.
    $h = ''
    try { $h = [Net.Dns]::GetHostName() } catch { $h = '' }
    if (-not $h) { $h = "$env:COMPUTERNAME" }
    $h = ConvertTo-KocName ($h.Split('.')[0].ToLowerInvariant())
    if ($h -eq '' -or $h -like 'localhost*') { $h = 'player-{0:x4}' -f (Get-Random -Maximum 65536) }
    $h
}

# ------------------------------------------------------------- helpers ----
function Join-KocArgument([string[]]$List) {
    # One command line, quoted the way the Microsoft C runtime splits it.
    $out = foreach ($a in $List) {
        if ($a -ne '' -and $a -notmatch '[\s"]') { $a }
        else { '"' + (($a -replace '(\\*)"', '$1$1\"') -replace '(\\+)$', '$1$1') + '"' }
    }
    $out -join ' '
}

function Test-KocPort([int]$Port) {
    $c = New-Object Net.Sockets.TcpClient
    try { return ($c.ConnectAsync('127.0.0.1', $Port).Wait(500) -and $c.Connected) }
    catch { return $false }
    finally { $c.Close() }
}

function Test-KocElevated {
    if (-not $OnWindows) { return $false }
    try {
        $id = [Security.Principal.WindowsIdentity]::GetCurrent()
        return (New-Object Security.Principal.WindowsPrincipal $id).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
    } catch { return $false }
}

function Invoke-KocExe([string]$Exe, [string[]]$List) {
    $psi = New-Object Diagnostics.ProcessStartInfo
    $psi.FileName = $Exe
    $psi.Arguments = Join-KocArgument $List
    # The server opens data.zip and tools\ relative to its working directory.
    $psi.WorkingDirectory = Split-Path -Parent $Exe
    $psi.UseShellExecute = $false   # stay in this console
    [Diagnostics.Process]::Start($psi)
}

function Close-KocTree([Diagnostics.Process]$Proc) {
    if ($Proc.HasExited) { return }
    # Windows PowerShell turns a native program's stderr into errors, which
    # 'Stop' would make fatal.
    $ErrorActionPreference = 'Continue'
    if ($OnWindows) { & taskkill.exe /PID $Proc.Id /T /F 2>&1 | Out-Null }
    else { $Proc.Kill() }
}

function Send-KocCtrlC {
    # Ctrl+C to every process in this console: the server (which then stops
    # its PostgreSQL and Redis) and this script, whose finally block waits.
    if (-not $OnWindows) { return $false }
    try {
        if (-not ('KocNative.Console' -as [type])) {
            Add-Type -Namespace KocNative -Name Console -MemberDefinition @'
[System.Runtime.InteropServices.DllImport("kernel32.dll")]
public static extern bool GenerateConsoleCtrlEvent(uint dwCtrlEvent, uint dwProcessGroupId);
'@
        }
        return [KocNative.Console]::GenerateConsoleCtrlEvent(0, 0)
    } catch { return $false }
}

# ---------------------------------------------------------- LAN discovery ----
function Find-KocServer {
    # One object (Addr "<ip>:<port>", Locked "0"/"1", Name) per server heard
    # within 3 s; the parsing matches koc's scan().
    $u = New-Object Net.Sockets.UdpClient
    try {
        $u.Client.SetSocketOption([Net.Sockets.SocketOptionLevel]::Socket,
                                  [Net.Sockets.SocketOptionName]::ReuseAddress, $true)
        $u.Client.Bind((New-Object Net.IPEndPoint ([Net.IPAddress]::Any), $AnnouncePort))
        $u.Client.ReceiveTimeout = 300
        $seen = [ordered]@{}
        $from = New-Object Net.IPEndPoint ([Net.IPAddress]::Any), 0
        $end = [DateTime]::UtcNow.AddSeconds(3)
        while ([DateTime]::UtcNow -lt $end) {
            try { $data = $u.Receive([ref]$from) } catch { continue }
            $f = [Text.Encoding]::UTF8.GetString($data, 0, [Math]::Min($data.Length, 512)).Split([char[]]' ', 4)
            if ($f.Count -eq 4 -and $f[0] -ceq 'KOCITY1' -and $f[1] -match '^[0-9]+$') {
                $seen["$($from.Address):$($f[1])"] = @($f[2], $f[3])
            }
        }
        foreach ($k in $seen.Keys) {
            [pscustomobject]@{ Addr = $k; Locked = $seen[$k][0]; Name = $seen[$k][1] }
        }
    } finally { $u.Close() }
}

# ---------------------------------------------------------------- server ----
function Invoke-KocServer {
    if ($script:LogFile) {
        [void](New-Item -ItemType Directory -Force -Path (Split-Path -Parent $script:LogFile))
        [IO.File]::WriteAllText($script:LogFile, '')
    }
    if ($OnWindows) { try { $Host.UI.RawUI.WindowTitle = 'Knockout City Server' } catch { $null = $_ } }
    if (-not (Test-Path -LiteralPath $ServerExe -PathType Leaf)) { Exit-Koc "$ServerExe is missing" }
    # Its bundled PostgreSQL refuses to run with administrator rights.
    if (Test-KocElevated) {
        Exit-Koc 'the server must not run as Administrator (its PostgreSQL refuses to start): use a window that is not elevated'
    }
    $mutex = New-Object Threading.Mutex $false, 'Local\knockoutcity-server'
    $owned = $false
    try { $owned = $mutex.WaitOne(0) } catch [Threading.AbandonedMutexException] { $owned = $true }
    if (-not $owned) { Exit-Koc 'a Knockout City server is already running for this user' }

    # koc's server_args, minus -backend_db/-backend_redis_*: the server then
    # starts its bundled PostgreSQL and Redis itself.
    $sargs = @("-backend_port=$Port", "-server_min_port=$Port", "-server_max_port=$($Port + 99)")
    if ($script:Secret) { $sargs += "-secret=$($script:Secret)" }
    if ($script:MaxPlayers) { $sargs += "-backend_tunable_user_connections_max_per_backend=$($script:MaxPlayers)" }
    $pw = if ($script:Secret) { ' (password set)' } else { '' }
    Write-KocMessage "server `"$($script:Name)`" on TCP $Port, UDP $Port-$($Port + 99)$pw"
    Write-KocMessage "server logs: $ServerLogs"

    # Host mode: stop when the launcher that started this server exits (its
    # handle, opened now, can't be confused with a later process of that id).
    $parent = $null
    if ($script:ParentPid) {
        try { $parent = [Diagnostics.Process]::GetProcessById($script:ParentPid); [void]$parent.Handle }
        catch { Exit-Koc 'the launcher that started this server has already exited' }
    }

    $udp = $null
    $bytes = $null
    $to = $null
    if ($script:Announce) {
        # "KOCITY1 <port> <locked 0|1> <name>" to 255.255.255.255:23599 every 2 s.
        $udp = New-Object Net.Sockets.UdpClient
        $udp.EnableBroadcast = $true
        $locked = if ($script:Secret) { 1 } else { 0 }
        $bytes = [Text.Encoding]::UTF8.GetBytes("KOCITY1 $Port $locked $($script:Name)")
        $to = New-Object Net.IPEndPoint ([Net.IPAddress]::Broadcast), $AnnouncePort
    }

    $proc = Invoke-KocExe $ServerExe $sargs
    $stopping = $false
    try {
        do {
            if ($udp -and -not $stopping) {
                try { [void]$udp.Send($bytes, $bytes.Length, $to) } catch { $null = $_ }
            }
            if (-not $stopping -and $parent -and $parent.HasExited) {
                Write-KocMessage 'the launcher has exited; stopping the server'
                $stopping = $true
                if (-not (Send-KocCtrlC)) { Close-KocTree $proc }
            }
        } until ($proc.WaitForExit(2000))
    } finally {
        # Also reached on Ctrl+C, which the server gets as well: give it time
        # to stop its PostgreSQL and Redis.
        if ($udp) { $udp.Close() }
        if (-not $proc.HasExited) {
            Write-KocMessage 'waiting for the server to stop'
            if (-not $proc.WaitForExit(20000)) {
                Write-KocMessage 'the server did not stop within 20 s; ending it'
                Close-KocTree $proc
            }
        }
        $mutex.ReleaseMutex()
    }
    $code = $proc.ExitCode
    if ($code -ne 0 -and -not $stopping) {
        Write-KocMessage "the server exited with code $code (logs: $ServerLogs)"
        Wait-KocClose
    }
    exit $code
}

# ---------------------------------------------------------------- client ----
function Select-KocMode {
    # Returns the mode (host|join) and the address; koc's choose().
    while ($true) {
        $servers = @()
        try { $servers = @(Find-KocServer) }
        catch { Write-KocMessage "can't listen for LAN servers on UDP ${AnnouncePort}: $($_.Exception.Message)" }
        $rows = @()
        foreach ($s in $servers) {
            $pw = if ($s.Locked -eq '1') { ', password' } else { '' }
            $rows += [pscustomobject]@{ Id = "join:$($s.Addr)"; Label = "Join $($s.Name) ($($s.Addr))$pw" }
        }
        $rows += [pscustomobject]@{ Id = 'host'; Label = 'Host a game on this PC' }
        $rows += [pscustomobject]@{ Id = 'other'; Label = 'Join another address...' }
        $rows += [pscustomobject]@{ Id = 'rescan'; Label = 'Look for LAN servers again' }
        $addr = ''
        if ([Console]::IsInputRedirected) {
            # No way to ask: join the first LAN server, else host.
            $pick = $rows[0].Id
        } else {
            Write-Host "Knockout City (player $($script:Name))"
            for ($i = 0; $i -lt $rows.Count; $i++) { Write-Host ('  {0}) {1}' -f ($i + 1), $rows[$i].Label) }
            $n = Read-Host 'Choice [1]'
            if (-not $n) { $n = '1' }
            if ($n -notmatch '^[0-9]{1,3}$' -or [int]$n -lt 1 -or [int]$n -gt $rows.Count) { Exit-Koc 'invalid choice' }
            $pick = $rows[[int]$n - 1].Id
            if ($pick -eq 'other') { $addr = Read-Host 'Server address (host[:port])' }
        }
        if ($pick -eq 'rescan') { continue }
        if ($pick -eq 'host') { return 'host', '' }
        if ($pick -like 'join:*') { return 'join', $pick.Substring(5) }
        if (-not $addr) { exit 0 }
        return 'join', $addr
    }
}

function Invoke-KocClient([string]$Mode, [string]$Addr) {
    if (-not (Test-Path -LiteralPath $ClientExe -PathType Leaf)) {
        Exit-Koc "Knockout City is not installed ($ClientExe is missing): install the knockoutcity-steam package (googet install knockoutcity-steam)"
    }
    if (-not $Mode) { $Mode, $Addr = Select-KocMode }
    $cargs = @("-username=$($script:Name)")
    if ($script:Secret) { $cargs += "-secret=$($script:Secret)" }
    if ($Mode -eq 'host') {
        [void](New-Item -ItemType Directory -Force -Path $StateDir)
        $log = Join-Path $StateDir 'server.log'
        Write-KocMessage "starting a local server (log: $log)"
        # A second PowerShell in its own (minimized) console, so its Ctrl+C
        # reaches only the server; it stops the server when this one exits.
        $sopts = @('-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', $PSCommandPath, 'server',
                   '--name', $script:Name, '--port', "$Port", '--parent', "$PID", '--log', $log)
        if ($script:Secret) { $sopts += '--secret', $script:Secret }
        if ($script:MaxPlayers) { $sopts += '--max-players', $script:MaxPlayers }
        if (-not $script:Announce) { $sopts += '--no-announce' }
        $sp = @{ FilePath = (Get-Process -Id $PID).Path; ArgumentList = (Join-KocArgument $sopts); PassThru = $true }
        if ($OnWindows) { $sp.WindowStyle = 'Minimized' }
        $server = Start-Process @sp
        $up = $false
        for ($i = 0; $i -lt 300; $i++) {
            if (Test-KocPort $Port) { $up = $true; break }
            if ($server.HasExited) { Exit-Koc "the local server stopped, see $log and $ServerLogs" }
            Start-Sleep -Seconds 1
        }
        if (-not $up) { Exit-Koc "the local server did not come up within 5 minutes, see $log and $ServerLogs" }
        $Addr = "127.0.0.1:$Port"
    }
    if ($Addr -notmatch ':') { $Addr = "${Addr}:23600" }
    Write-KocMessage "joining $Addr as $($script:Name)"
    $game = Invoke-KocExe $ClientExe (@("-backend=$Addr") + $cargs + $script:Extra)
    # Wait in steps, so Ctrl+C here still works.
    while (-not $game.WaitForExit(500)) { }
    if ($Mode -eq 'host') { Write-KocMessage 'the game has exited; the local server stops now' }
}

# ------------------------------------------------------------------ main ----
$Argv = @($args)
Read-KocConf
$Role = 'client'
$Mode = ''
$Addr = ''
$script:Extra = @()
$SetName = ''
$SetSecret = $null
$Port = '23600'
$script:MaxPlayers = ''
$script:Announce = $true
$script:ParentPid = 0

$Opts = @{
    '--server-mode' = 'server'; '-server' = 'server'; '-servermode' = 'server'
    '--host' = 'host'; '-host' = 'host'
    '--join' = 'join'; '-join' = 'join'
    '--scan' = 'scan'; '-scan' = 'scan'
    '--name' = 'name'; '-name' = 'name'
    '--secret' = 'secret'; '-secret' = 'secret'
    '--port' = 'port'; '-port' = 'port'
    '--max-players' = 'maxp'; '-maxplayers' = 'maxp'
    '--no-announce' = 'noannounce'; '-noannounce' = 'noannounce'
    '--pause' = 'pause'; '--parent' = 'parent'; '--log' = 'log'
    '-h' = 'help'; '--help' = 'help'; '-help' = 'help'; '-?' = 'help'; '/?' = 'help'
}

$i = 0
if ($Argv.Count -gt $i -and "$($Argv[$i])" -eq 'server') { $Role = 'server'; $i++ }
if ($Argv.Count -gt $i -and "$($Argv[$i])" -eq 'client') { $i++ }
function Get-KocValue([string]$Opt, [string]$What) {
    # The value after option $Opt (at $i), or an error.
    if ($script:i + 1 -ge $Argv.Count) { Exit-Koc "$Opt needs $What" }
    $script:i += 2
    "$($Argv[$script:i - 1])"
}
while ($i -lt $Argv.Count) {
    $a = "$($Argv[$i])"
    $o = $Opts[$a]
    switch ($o) {
        'server'     { $Role = 'server'; $i++ }
        'host'       { $Mode = 'host'; $i++ }
        'join'       { $Mode = 'join'; $Addr = Get-KocValue $a 'an address'; if (-not $Addr) { Exit-Koc "$a needs an address" } }
        'scan' {
            foreach ($s in @(Find-KocServer)) {
                $pw = if ($s.Locked -eq '1') { ' (password)' } else { '' }
                '{0,-21} {1}{2}' -f $s.Addr, $s.Name, $pw
            }
            exit 0
        }
        'name'       { $SetName = Get-KocValue $a 'a value'; if (-not $SetName) { Exit-Koc "$a needs a value" } }
        'secret'     {
            # A missing value clears the password, like an empty one.
            if ($i + 1 -lt $Argv.Count) { $SetSecret = Get-KocValue $a 'a value' } else { $SetSecret = ''; $i++ }
            $script:Secret = $SetSecret
        }
        'port'       { $Port = Get-KocValue $a 'a value' }
        'maxp'       { $script:MaxPlayers = Get-KocValue $a 'a value' }
        'noannounce' { $script:Announce = $false; $i++ }
        'pause'      { $script:Pause = $true; $i++ }
        'parent'     { $p = Get-KocValue $a 'a process id'; if ($p -notmatch '^[0-9]{1,9}$') { Exit-Koc "invalid --parent $p" }; $script:ParentPid = [int]$p }
        'log'        { $script:LogFile = Get-KocValue $a 'a file' }
        'help' {
            foreach ($l in [IO.File]::ReadAllLines($PSCommandPath) | Select-Object -Skip 1) {
                if ($l -notmatch '^#') { break }
                $l -replace '^# ?', ''
            }
            exit 0
        }
        default {
            if ($a -eq '--') { $script:Extra += @($Argv | Select-Object -Skip ($i + 1)); $i = $Argv.Count }
            else { $script:Extra += $a; $i++ }
        }
    }
}
if ($Port -notmatch '^[0-9]{1,5}$' -or [int]$Port -lt 1024 -or [int]$Port -gt 65000) { Exit-Koc "invalid --port $Port" }
$Port = [int]$Port
if ($script:MaxPlayers -and $script:MaxPlayers -notmatch '^[0-9]{1,9}$') { Exit-Koc "invalid --max-players $($script:MaxPlayers)" }
if ($SetName) { $script:Name = ConvertTo-KocName $SetName }
if (-not $script:Name) { $script:Name = Get-KocDefaultName }
# Persist explicitly given settings (and the generated name).
if ($SetName -or $null -ne $SetSecret -or -not (Test-Path -LiteralPath $Conf -PathType Leaf)) { Save-KocConf }

if ($Role -eq 'server') { Invoke-KocServer } else { Invoke-KocClient $Mode $Addr }
