# Суулгагч. Бүх зүйл (Python, сангууд, ~0.5GB AI загвар) ЭНЭ хавтас дотор суна.
# Устгахдаа uninstall.bat-ийг ажиллуулна (эсвэл энэ хавтсыг устгана).
param([switch]$NoPrompt)
Set-Location $PSScriptRoot
$env:UV_PYTHON_INSTALL_DIR = "$PSScriptRoot\.cache\python"
$env:UV_CACHE_DIR = "$PSScriptRoot\.cache\uv"
$env:HF_HOME = "$PSScriptRoot\.cache\huggingface"

if (-not (Get-Command uv -ErrorAction SilentlyContinue)) {
    Write-Host "uv олдсонгүй. Эхлээд суулгана уу: https://docs.astral.sh/uv/getting-started/installation/"
    exit 1
}

Write-Host "1/4 Python ба сангуудыг суулгаж байна..."
if (-not (Test-Path .venv)) { uv venv --python 3.12 .venv; if ($LASTEXITCODE) { exit 1 } }
uv pip install --python .venv -e ".[ui,dev]"; if ($LASTEXITCODE) { exit 1 }

Write-Host "2/4 .env тохиргоо..."
if (-not (Test-Path .env)) {
    # Reranker-ийг унтраав: CPU дээр удаан, мөн 2GB нэмэлт татан авалт
    (Get-Content .env.example -Encoding UTF8) + "MHA_RERANK_MODEL=" | Set-Content .env -Encoding UTF8
}
if ((Get-Content .env -Raw -Encoding UTF8) -match "your-key-here" -and -not $NoPrompt) {
    Write-Host "Notepad нээгдэнэ. GEMINI_API_KEY=your-key-here гэсэн хэсэгт aistudio.google.com-оос авсан түлхүүрээ тавиад хадгалж хаана уу."
    Start-Process notepad .env -Wait
}

Write-Host "3/4 Индекс бүтээж байна (эхний удаа ~0.5GB загвар татна)..."
.\.venv\Scripts\mha.exe ingest; if ($LASTEXITCODE) { exit 1 }

Write-Host "4/4 Ширээний товчлол үүсгэж байна..."
$lnk = Join-Path ([Environment]::GetFolderPath("Desktop")) "Mongol History Agent.lnk"  # WScript нь кирилл нэртэй .lnk хадгалж чаддаггүй
$s = (New-Object -ComObject WScript.Shell).CreateShortcut($lnk)
$s.TargetPath = "$PSScriptRoot\start.bat"
$s.WorkingDirectory = $PSScriptRoot
$s.Save()

Write-Host "`nБэлэн! Ширээн дээрх 'Mongol History Agent' товчлолоор нээнэ."
