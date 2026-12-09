# Бүгдийг устгана: товчлол, энэ хавтас (Python, сангууд, AI загвар, индекс, таны нэмсэн эх сурвалж).
$dir = $PSScriptRoot
$lnk = Join-Path ([Environment]::GetFolderPath("Desktop")) "Mongol History Agent.lnk"  # WScript нь кирилл нэртэй .lnk хадгалж чаддаггүй
Write-Host "Устгагдах: $dir"
Write-Host "АНХААР: data\raw доторх таны нэмсэн эх сурвалж, .env дахь түлхүүр мөн устна."
if ((Read-Host "Үргэлжлүүлэх үү? (y/n)") -ne "y") { exit }
Get-Process | Where-Object { $_.Path -like "$dir\*" } | Stop-Process -Force -ErrorAction SilentlyContinue
Remove-Item $lnk -ErrorAction SilentlyContinue
Set-Location $env:TEMP
Remove-Item -Recurse -Force $dir
if (Test-Path $dir) { Write-Host "Зарим файл устсангүй (ашиглагдаж байж магадгүй). Компьютерээ дахин асаагаад $dir хавтсыг гараар устгана уу." }
else { Write-Host "Бүрэн устлаа." }
