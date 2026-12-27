$d = "$env:USERPROFILE\geng-terminal-probe"
Set-Location $d
$env:PROBE_LOG = "$d\log.txt"
$cases = @(
  @("type","child:restore","mode:after"), @("resize","child:restore","mode:after"),
  @("none","child:norestore","mode:after"), @("none","child:crash","mode:after"),
  @("none","child:terminate","mode:after"), @("none","cmd:norestore","mode:after"),
  @("none","ps:norestore","mode:after"), @("close","child:restore","")
)
foreach ($k in $cases) {
  Remove-Item -ErrorAction SilentlyContinue log.txt
  Write-Output "=== $($k -join ' ')"
  if ($k[2]) { & .\host.exe $k[0] $k[1] $k[2] } else { & .\host.exe $k[0] $k[1] }
  Start-Sleep -Milliseconds 300
  if (Test-Path log.txt) { Get-Content log.txt }
}
