$ErrorActionPreference = 'Stop'
$sourceDir = $PSScriptRoot
$pythonPath = Join-Path $sourceDir '.venv/Scripts/python.exe'
if (-not (Test-Path -LiteralPath $pythonPath)) {
    throw '先にREADMEの手順で仮想環境とビルド依存関係を準備してください。'
}
Push-Location $sourceDir
try {
    & $pythonPath -c "import struct,sys; assert sys.platform == 'win32' and struct.calcsize('P') == 8"
    if ($LASTEXITCODE -ne 0) { throw 'Windows x64のPythonが必要です。' }
    & $pythonPath -c "import tkinter as tk; r=tk.Tk(); r.withdraw(); r.update_idletasks(); r.destroy()"
    if ($LASTEXITCODE -ne 0) { throw 'Tkinterを初期化できないためビルドを中止しました。' }
    & $pythonPath -m unittest discover -s tests -v
    if ($LASTEXITCODE -ne 0) { throw 'テストに失敗しました。' }
    & $pythonPath tools/verify_puzzles.py
    if ($LASTEXITCODE -ne 0) { throw '問題検証に失敗しました。' }
    $problemPath = Join-Path $sourceDir 'data/puzzles.json'
    $commonArgs = @('--clean', '--noconfirm', '--windowed', '--name', 'Sudoku',
        '--add-data', ($problemPath + ':data'), '--specpath', 'build', 'main.py')
    & $pythonPath -m PyInstaller --onedir --distpath build/onedir @commonArgs
    if ($LASTEXITCODE -ne 0) { throw 'フォルダー形式のビルドに失敗しました。' }
    if (-not (Test-Path -LiteralPath 'build/onedir/Sudoku/_internal/data/puzzles.json')) {
        throw '問題データが同梱されていません。'
    }
    if (-not (Test-Path -LiteralPath 'build/onedir/Sudoku/_internal/_tcl_data/init.tcl')) {
        throw 'Tcl/Tkが同梱されていません。'
    }
    & $pythonPath -m PyInstaller --onefile --distpath dist @commonArgs
    if ($LASTEXITCODE -ne 0) { throw '単一exeのビルドに失敗しました。' }
    Write-Output "配布物: $sourceDir/dist/Sudoku.exe"
} finally {
    Pop-Location
}
