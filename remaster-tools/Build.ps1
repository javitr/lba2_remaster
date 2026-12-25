param([int]$Jobs = 8, [switch]$Shadow)
. "$PSScriptRoot\Common.ps1"
$prefix = 'C:/msys64/mingw64'
$repo = Join-Path $root 'lba2-classic-community'
$build = Join-Path $work 'build-sdl2'
$stage = Join-Path $work 'dev-win64'
if ($Shadow) { $stage = Join-Path $work 'shadow-win64' }
$oldPath = $env:Path
try {
    $env:Path = "$prefix/bin;$oldPath"
    # The WindowsApps alias can be present without a runnable interpreter.
    $python = Join-Path $env:USERPROFILE 'AppData\Local\Programs\Python\Python310\python.exe'
    $testOptions = @()
    if (Test-Path $python) {
        $testOptions = @("-DRECORD_TEST_PYTHON:FILEPATH=$python", "-DSCENE_ASM_TEST_PYTHON:FILEPATH=$python")
    }
    cmake -S $repo -B $build -G Ninja "-DCMAKE_PREFIX_PATH=$prefix" "-DCMAKE_C_COMPILER=$prefix/bin/cc.exe" "-DCMAKE_CXX_COMPILER=$prefix/bin/c++.exe" "-DCMAKE_RC_COMPILER=$prefix/bin/windres.exe" -DCMAKE_BUILD_TYPE=Release -DPLATFORM_BACKEND=sdl2 -DSOUND_BACKEND=sdl -DMVIDEO_BACKEND=smacker -DENABLE_ASM=OFF -DLBA2_BUILD_TESTS=ON -DLBA2_BUILD_ASM_EQUIV_TESTS=OFF @testOptions
    if ($LASTEXITCODE) { throw 'Configure failed' }
    cmake --build $build --target lba2cc --parallel $Jobs
    if ($LASTEXITCODE) { throw 'Build failed' }
    New-Item -ItemType Directory -Force $stage | Out-Null
    Copy-Item "$build\SOURCES\lba2cc.exe" $stage
    foreach ($dll in 'SDL2.dll','libgcc_s_seh-1.dll','libstdc++-6.dll','libwinpthread-1.dll') {
        Copy-Item "$prefix/bin/$dll" $stage
    }
} finally { $env:Path = $oldPath }
& "$stage\lba2cc.exe" --version
if ($LASTEXITCODE) { throw 'Development binary failed to start' }
