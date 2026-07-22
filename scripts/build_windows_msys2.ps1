$ErrorActionPreference = "Stop"

$ProjectRoot = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)
$Bash = "C:\msys64\usr\bin\bash.exe"

if (-not (Test-Path $Bash)) {
    throw "No se encontro MSYS2 en C:\msys64. Instale MSYS2 antes de compilar."
}

$Drive = $ProjectRoot.Substring(0, 1).ToLower()
$PathWithoutDrive = $ProjectRoot.Substring(2) -replace "\\", "/"
$ProjectRootUnix = "/$Drive$PathWithoutDrive"

Push-Location $ProjectRoot
try {
    $cmd = @"
export HOME=/tmp
export PATH=/mingw64/bin:/usr/bin:`$PATH
cd $ProjectRootUnix
mkdir -p build tmp/msys
export TMPDIR=$ProjectRootUnix/tmp/msys
export TMP=$ProjectRootUnix/tmp/msys
export TEMP=$ProjectRootUnix/tmp/msys
mpicxx -O3 -std=c++17 -fopenmp -Wall -Wextra src/simulator.cpp -o build/iot_mpi_simulator.exe -lmosquitto
"@
    & $Bash -lc $cmd
    Write-Host "Compilado: build\iot_mpi_simulator.exe"
}
finally {
    Pop-Location
}
