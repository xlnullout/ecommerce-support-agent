$ErrorActionPreference = "Stop"
Set-Location (Split-Path -Parent $PSScriptRoot)
$python = ".venv\Scripts\python.exe"
$probe = "import onnxruntime as ort; print(ort.__version__, ort.get_available_providers())"
& $python -c $probe
if ($LASTEXITCODE -eq 0) { return }
$source = "C:\Program Files\Java\jdk-25.0.5.1\bin\msvcp140.dll"
$expected = "B99EB28A471311113F5C4109CB3C463F39CFD9BDB3B07F706204DEDDDB4516A1"
if ((Get-FileHash $source).Hash -ne $expected -or (Get-AuthenticodeSignature $source).Status -ne "Valid") {
    throw "Local runtime signature or version mismatch."
}
$site = ".venv\Lib\site-packages"
Copy-Item $source "$site\msvcp140.dll"
Set-Content "$site\local_vc_runtime.pth" 'import ctypes,sys; sys._local_vc_runtime = ctypes.WinDLL(sys.prefix + "/Lib/site-packages/msvcp140.dll")' -Encoding ascii
& $python -c $probe
if ($LASTEXITCODE -ne 0) { throw "ONNX Runtime import failed." }
