# Compatibility wrapper. Real installer lives in scripts/install.ps1
$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
& "$ScriptDir/scripts/install.ps1" @args
