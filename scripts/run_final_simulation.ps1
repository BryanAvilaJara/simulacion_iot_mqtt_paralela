param(
    [int]$Processes = 1,
    [int]$Threads = 8,
    [int]$Sensors = 10000,
    [int]$Interval = 2,
    [int]$Duration = 60,
    [string]$Broker = "127.0.0.1"
)

$ErrorActionPreference = "Stop"

$ProjectRoot = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)
$CityExe = Join-Path $ProjectRoot "build\iot_mpi_simulator_city.exe"
$GridExe = Join-Path $ProjectRoot "build\iot_mpi_simulator_grid.exe"
$Exe = Join-Path $ProjectRoot "build\iot_mpi_simulator.exe"
$MpiExec = "C:\Program Files\Microsoft MPI\Bin\mpiexec.exe"

$env:PATH = "C:\msys64\mingw64\bin;$env:PATH"

if (Test-Path $CityExe) {
    $Exe = $CityExe
}
elseif (Test-Path $GridExe) {
    $Exe = $GridExe
}

if (-not (Test-Path $Exe)) {
    throw "No se encontro el simulador compilado. Ejecute: .\scripts\build_windows_msys2.ps1"
}

Push-Location $ProjectRoot
try {
    if ($Processes -gt 1) {
        if (-not (Test-Path $MpiExec)) {
            throw "No se encontro Microsoft MPI. Instale Microsoft.msmpi o use Processes=1."
        }
        & $MpiExec -n $Processes $Exe --sensors $Sensors --threads $Threads --interval $Interval --duration $Duration --broker $Broker
    }
    else {
        & $Exe --sensors $Sensors --threads $Threads --interval $Interval --duration $Duration --broker $Broker
    }
}
finally {
    Pop-Location
}
