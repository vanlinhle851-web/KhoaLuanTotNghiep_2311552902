param([string]$In, [string]$OutDocx, [string]$OutPdf)
$ErrorActionPreference = "Stop"
$word = New-Object -ComObject Word.Application
$word.Visible = $false
$word.DisplayAlerts = 0
$log = Join-Path $env:TEMP "vntsr_thesis_word.log"
function L($m) { ((Get-Date).ToString("HH:mm:ss") + " " + $m) | Out-File -Append -Encoding utf8 $log }
function Set-TocStyle($doc, $id, $indentCm, $bold) {
  $st = $null
  foreach ($x in $doc.Styles) { if ($x.NameLocal -ieq $id) { $st = $x; break } }
  if ($null -eq $st) { L ("missing style " + $id); return }
  $st.Font.Name = "Times New Roman"; $st.Font.Size = 13; $st.Font.Bold = $bold
  $pf = $st.ParagraphFormat
  $pf.LeftIndent = $word.CentimetersToPoints($indentCm)
  $pf.RightIndent = $word.CentimetersToPoints(0.6)
  $pf.FirstLineIndent = 0
  $pf.SpaceBefore = 0; $pf.SpaceAfter = 2
  $pf.LineSpacingRule = 5; $pf.LineSpacing = 14.4   # bội 1,2 dòng
  $pf.Alignment = 0
}
try {
  L "open"
  $doc = $word.Documents.Open($In, $false, $false, $false)
  L "fields1"; $doc.Fields.Update() | Out-Null
  L "toc1"; foreach ($t in $doc.TablesOfContents) { $t.Update() }
  L "styles"
  # Word dựng lại kiểu "toc N" theo mặc định khi cập nhật; đặt lại theo quy định trình bày
  Set-TocStyle $doc "toc 1" 0.0 $true    # toc 1: dòng chương
  Set-TocStyle $doc "toc 2" 0.5 $false   # toc 2
  Set-TocStyle $doc "toc 3" 1.0 $false   # toc 3
  Set-TocStyle $doc "toc 9" 0.0 $false   # toc 9: danh mục bảng, hình
  L "repag1"; $doc.Repaginate()
  L "toc2"; foreach ($t in $doc.TablesOfContents) { $t.Update() }
  $doc.Repaginate()
  foreach ($t in $doc.TablesOfContents) { $t.UpdatePageNumbers() }
  $doc.Fields.Update() | Out-Null
  foreach ($s in $doc.Sections) { foreach ($f in $s.Footers) { $f.Range.Fields.Update() | Out-Null } }
  L "save"; $doc.SaveAs2($OutDocx, 16)
  L "pdf"; $doc.ExportAsFixedFormat($OutPdf, 17)
  Write-Output ("pages=" + $doc.ComputeStatistics(2))
  L "close"; $doc.Close($false)
} finally { $word.Quit() }
