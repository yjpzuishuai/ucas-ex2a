param(
    [string]$Name = "尹京鹏",
    [string]$StudentId = "202628015059026",
    [string]$Video = "..\meeting_01.mp4",
    [string]$Report = "docs\实验2A_报告.docx"
)

$root = Split-Path $PSScriptRoot -Parent
$folder = "${Name}_${StudentId}_EX2A"
$srcName = "${Name}_${StudentId}_ex2A_src"
$dist = Join-Path $root "dist"
$target = Join-Path $dist $folder
$zip = Join-Path $dist "$folder.zip"

if (Test-Path $target) { Remove-Item $target -Recurse -Force }
New-Item -ItemType Directory -Path $target -Force | Out-Null

$srcTarget = Join-Path $target $srcName
New-Item -ItemType Directory -Path $srcTarget -Force | Out-Null
foreach ($item in @("src", "tools")) {
    $source = Join-Path $root $item
    if (Test-Path $source) {
        Copy-Item $source -Destination $srcTarget -Recurse -Force
    }
}
# 运行日志随源码一起提交，便于复核；报告已内嵌图表，不再重复打包 figures
$docsTarget = Join-Path $srcTarget "docs"
New-Item -ItemType Directory -Path $docsTarget -Force | Out-Null
foreach ($item in @("logs")) {
    $source = Join-Path $root "docs\$item"
    if (Test-Path $source) {
        Copy-Item $source -Destination $docsTarget -Recurse -Force
    }
}
Get-ChildItem $srcTarget -Recurse -Directory -Filter "__pycache__" | Remove-Item -Recurse -Force
Get-ChildItem $srcTarget -Recurse -File -Include "*.pyc" | Remove-Item -Force

$reportPath = Join-Path $root $Report
if (Test-Path $reportPath) {
    Copy-Item $reportPath (Join-Path $target "${Name}_${StudentId}_ex2A_report.docx") -Force
    $pdf = Join-Path $root "docs\实验2A_报告.pdf"
    if (Test-Path $pdf) {
        Copy-Item $pdf (Join-Path $target "${Name}_${StudentId}_ex2A_report.pdf") -Force
    }
} else {
    Write-Warning "未找到实验报告：$reportPath"
}

$videoPath = Join-Path $root $Video
if (Test-Path $videoPath) {
    Copy-Item $videoPath (Join-Path $target "${Name}_${StudentId}_ex2A_play.mp4") -Force
} else {
    Write-Warning "未找到演示视频：$videoPath"
}

if (Test-Path $zip) { Remove-Item $zip -Force }
Compress-Archive -Path $target -DestinationPath $zip -CompressionLevel Optimal
Write-Host ""
Write-Host "提交目录：$target"
Write-Host "提交压缩包：$zip"
Write-Host "请确认：ZIP 未加密、视频已放入、Git 链接已写入报告。"
