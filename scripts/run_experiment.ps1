param(
    [int[]]$Processes = @(1, 2, 4, 8),
    [int[]]$Threads = @(1, 2, 4, 8, 16, 32),
    [int[]]$Sensors = @(10000, 50000, 100000),
    [int]$Interval = 5,
    [int]$Duration = 60,
    [string]$Broker = "127.0.0.1",
    [string]$Executable = ".\build\iot_mpi_simulator.exe",
    [string]$Output = ".\docs\03_ANEXOS_RESULTADOS\experiments.csv"
)

$ErrorActionPreference = "Stop"
$MpiExec = "C:\Program Files\Microsoft MPI\Bin\mpiexec.exe"
$env:PATH = "C:\msys64\mingw64\bin;$env:PATH"

if (Test-Path ".\build\iot_mpi_simulator_city.exe") {
    $Executable = ".\build\iot_mpi_simulator_city.exe"
}
elseif (Test-Path ".\build\iot_mpi_simulator_grid.exe") {
    $Executable = ".\build\iot_mpi_simulator_grid.exe"
}

if (-not (Test-Path $Executable)) {
    throw "No se encontro $Executable. Compile primero con .\scripts\build_windows_msys2.ps1"
}

New-Item -ItemType Directory -Force .\docs\03_ANEXOS_RESULTADOS | Out-Null
"timestamp,processes,threads,sensors,interval_seconds,duration_seconds,throughput_msgs_s,total_messages,notes" | Set-Content $Output

foreach ($sensorCount in $Sensors) {
    foreach ($procCount in $Processes) {
        foreach ($threadCount in $Threads) {
            Write-Host "Ejecutando sensores=$sensorCount procesos=$procCount hilos=$threadCount"
            if ($procCount -gt 1) {
                if (-not (Test-Path $MpiExec)) {
                    throw "No se encontro Microsoft MPI en $MpiExec"
                }
                $cmdOutput = & $MpiExec -n $procCount $Executable --sensors $sensorCount --threads $threadCount --interval $Interval --duration $Duration --broker $Broker 2>&1
            }
            else {
                $cmdOutput = & $Executable --sensors $sensorCount --threads $threadCount --interval $Interval --duration $Duration --broker $Broker 2>&1
            }
            $joined = ($cmdOutput -join " ")
            $throughput = 0
            $messages = 0
            if ($joined -match "Mensajes enviados=([0-9]+), throughput=([0-9.]+)") {
                $messages = $Matches[1]
                $throughput = $Matches[2]
            }
            $note = if ($throughput -gt 0) { "ok" } else { "sin_throughput_revisar_salida" }
            "$((Get-Date).ToString('s')),$procCount,$threadCount,$sensorCount,$Interval,$Duration,$throughput,$messages,$note" | Add-Content $Output
        }
    }
}

Write-Host "Resultados guardados en $Output"
