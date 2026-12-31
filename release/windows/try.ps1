# Geng's MSI tried on Windows (docs/m4-windows.md §WN31), as the user who runs
# this and with no administrator's rights, in the desktop's session, with no
# window: installed, a program built and run for each target, replaced by
# another version, and removed, with PATH as it was. That user has to be logged
# in.
#
#   powershell -NoProfile -ExecutionPolicy Bypass -File try.ps1 -Msi A.msi -Next B.msi -Tools DIR
#
# B is a build of another version. DIR holds llvm-mingw-*\ and otp-*\, put on
# PATH for the programs alone; node is the machine's. It refuses to start where
# Geng is installed already. The last line is `try: pass` or `try: FAIL`.
param([Parameter(Mandatory)][string]$Msi, [Parameter(Mandatory)][string]$Next, [Parameter(Mandatory)][string]$Tools, [switch]$Within)
$ErrorActionPreference = "Stop"
$here = Join-Path $env:TEMP "geng-try"
$said = "$here\said.txt"

if (-not $Within) {
    $Msi, $Next, $Tools = $Msi, $Next, $Tools | ForEach-Object { (Resolve-Path $_).Path }
    if (Test-Path $here) { Remove-Item -Recurse -Force $here }
    New-Item -ItemType Directory $here | Out-Null
    # The desktop's session gives a program the rights a user's has, an
    # administrator's own among them; ssh gives all, and so does a task that
    # needs no session. runas /trustlevel gives too few to install anything.
    $task = "geng-try-$PID"
    $run = "--headless powershell.exe -NoProfile -ExecutionPolicy Bypass -File `"$PSCommandPath`" -Msi `"$Msi`" -Next `"$Next`" -Tools `"$Tools`" -Within"
    $who = New-ScheduledTaskPrincipal -UserId ([Security.Principal.WindowsIdentity]::GetCurrent().Name) -LogonType Interactive -RunLevel Limited
    $limit = New-ScheduledTaskSettingsSet -ExecutionTimeLimit (New-TimeSpan -Minutes 20) -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries
    Register-ScheduledTask -TaskName $task -Principal $who -Settings $limit -Action (New-ScheduledTaskAction -Execute conhost.exe -Argument $run) | Out-Null
    try {
        Start-ScheduledTask -TaskName $task
        $begun = Get-Date
        do {
            Start-Sleep 1
            $for = ((Get-Date) - $begun).TotalSeconds
            $over = (Test-Path $said) -and (Get-Content $said -Tail 1) -like "try: *"
        } while (-not $over -and $for -lt 1200 -and ((Test-Path $said) -or $for -lt 60))
        if (-not (Test-Path $said)) { "it did not start in a minute: is $env:USERNAME logged in to the desktop?" }
    } finally { Unregister-ScheduledTask -TaskName $task -Confirm:$false }
    $lines = if (Test-Path $said) { Get-Content $said -Encoding UTF8 } else { @() }
    $lines
    if (-not $lines -or $lines[-1] -ne "try: pass") {
        if (-not $lines -or $lines[-1] -ne "try: FAIL") { "try: FAIL" }
        exit 1
    }
    exit 0
}

function Say([string]$what) { Add-Content -Path $said -Value $what -Encoding UTF8 }
function Hold([bool]$ok, [string]$what) { if ($ok) { Say "ok    $what" } else { Say "FAIL  $what"; $script:bad = $true } }
# the user's PATH as the registry has it, its %NAMES% not read
function UserPath { $k = [Microsoft.Win32.Registry]::CurrentUser.OpenSubKey("Environment"); try { [string]$k.GetValue("Path", "", "DoNotExpandEnvironmentNames") } finally { $k.Close() } }
function Installed { Get-ItemProperty "HKCU:\Software\Microsoft\Windows\CurrentVersion\Uninstall\*", "HKLM:\Software\Microsoft\Windows\CurrentVersion\Uninstall\*" -ErrorAction SilentlyContinue | Where-Object { $_.PSObject.Properties["DisplayName"] -and $_.DisplayName -eq "Geng" } }
# whose Windows Installer says it is: 2 is one user's, 4 is the machine's. The
# entry in the list of apps is under HKEY_LOCAL_MACHINE for either
function Whose([string]$product) {
    $i = New-Object -ComObject WindowsInstaller.Installer
    $call = [Reflection.BindingFlags]
    foreach ($p in $i.GetType().InvokeMember("ProductsEx", $call::GetProperty, $null, $i, @($product, "", 7))) { $p.GetType().InvokeMember("Context", $call::GetProperty, $null, $p, $null) }
}
function Installer([string]$way, [string]$file, [string]$log) { (Start-Process msiexec.exe -ArgumentList $way, "`"$file`"", "/qn", "/norestart", "/l*v", "`"$here\$log`"" -Wait -PassThru).ExitCode }
function Parts([string]$path) { @($path -split ";" | Where-Object { $_ }) }

$bad = $false
$dir = "$env:LOCALAPPDATA\Programs\geng"
$last = $null
try {
    $admin = ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
    Hold (-not $admin) "no administrator's rights"
    if ((Test-Path $dir) -or @(Installed).Count) { throw "Geng is installed here already, in $dir" }
    $path = UserPath

    $last = $Msi
    Hold ((Installer "/i" $Msi "install.log") -eq 0) "installs"
    Hold (Test-Path "$dir\bin\geng.exe") "is in $dir"
    $now = @(Installed)
    Hold ($now.Count -eq 1) "is in the list of apps once"
    if ($now.Count -eq 1) { $whose = @(Whose $now[0].PSChildName) -join ","; Hold ($whose -eq "2") "is this user's alone, context $whose" }
    Hold (@(Parts (UserPath) | Where-Object { $_ -eq "$dir\bin\" }).Count -eq 1) "its bin is in the user's PATH once"
    $first = (& "$dir\bin\geng.exe" --version) -join ""
    Hold ($first -match "^\d+\.\d+\.\d+") "says its version, $first"

    $llvm = (Get-Item "$Tools\llvm-mingw-*")[0].FullName
    $otp = (Get-Item "$Tools\otp-*")[0].FullName
    $env:PATH = "$dir\bin;$llvm\bin;$otp\bin;$env:PATH"
    $env:XDG_CACHE_HOME = "$here\cache"
    foreach ($target in "node", "os", "beam", "browser") {
        New-Item -ItemType Directory "$here\a program\$target" | Out-Null
        Set-Location "$here\a program\$target"
        $verb = if ($target -eq "browser") { "make" } else { "run" }
        # what a program writes to stderr is not a fault in it
        $ErrorActionPreference = "Continue"
        $out = & geng.exe init "--platform=$target" 2>&1 | Out-String
        $made = $LASTEXITCODE
        if ($made -eq 0) { $out += & geng.exe $verb Main 2>&1 | Out-String; $made = $LASTEXITCODE }
        $ErrorActionPreference = "Stop"
        $shown = (@($out -split "[\r\n]+" | Where-Object { $_.Trim() }) | Select-Object -Last 1)
        Hold ($made -eq 0) "$verb for ${target}: $shown"
        if ($made -ne 0) { Say $out }
    }
    # its C in parts, each compiled to an object, as a package's C++ is
    Set-Location "$here\a program\os"
    $env:GENG_C_PARTS = "2"
    $ErrorActionPreference = "Continue"
    $out = & geng.exe make Main --output=parts.exe 2>&1 | Out-String
    $made = $LASTEXITCODE
    if ($made -eq 0) { $out = & .\parts.exe 2>&1 | Out-String; $made = $LASTEXITCODE }
    $ErrorActionPreference = "Stop"
    $env:GENG_C_PARTS = $null
    Hold ($made -eq 0) "make for os in two parts: $(($out -split "[\r\n]+" | Where-Object { $_.Trim() }) | Select-Object -Last 1)"
    if ($made -ne 0) { Say $out }
    Set-Location $here

    $last = $Next
    Hold ((Installer "/i" $Next "next.log") -eq 0) "another version installs over it"
    $now = @(Installed)
    Hold ($now.Count -eq 1 -and $now[0].DisplayVersion -ne ($first -split "[\s-]")[0]) "is the one in the list of apps, $($now.DisplayVersion)"
    Hold (@(Parts (UserPath) | Where-Object { $_ -eq "$dir\bin\" }).Count -eq 1) "its bin is in the user's PATH once still"
    Hold ((Installer "/x" $Next "remove.log") -eq 0) "is removed"
    $last = $null
    Hold (-not (Test-Path $dir)) "leaves no folder"
    Hold (@(Installed).Count -eq 0) "leaves the list of apps"
    Hold (-not (Test-Path "HKCU:\Software\Geng")) "leaves nothing in the registry"
    Hold (((Parts (UserPath)) -join ";") -ceq ((Parts $path) -join ";")) "leaves the user's PATH as it was"
} catch {
    Say "FAIL  $_"
    $bad = $true
} finally {
    if ($last) { Installer "/x" $last "clear.log" | Out-Null }
    if ($bad) { Say "try: FAIL" } else { Say "try: pass" }
}
