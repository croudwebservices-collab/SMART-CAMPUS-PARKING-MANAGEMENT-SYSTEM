$ErrorActionPreference = 'Stop'
$reportPath = Join-Path $PSScriptRoot '..\docs\Smart_Campus_Parking_Compact_Report.docx'
$pdfPath = [System.IO.Path]::ChangeExtension([System.IO.Path]::GetFullPath($reportPath), '.pdf')
$wordApp = New-Object -ComObject Word.Application
$wordApp.Visible = $false
$wordApp.DisplayAlerts = 0
try {
 $document = $wordApp.Documents.Open([System.IO.Path]::GetFullPath($reportPath))
 $tocRange = $document.Content.Duplicate
 $tocRange.Find.ClearFormatting()
 if (-not $tocRange.Find.Execute('TOC_PLACEHOLDER')) { throw 'Missing TOC placeholder' }
 $tocRange.Text = ''
 $toc = $document.TablesOfContents.Add($tocRange, $true, 1, 2, $false, '', $true, $true, '', $true, $true, $true)
 foreach ($styleId in @(-20,-21)) {
  $style = $document.Styles.Item($styleId)
  $style.Font.Name = 'Calibri'; $style.Font.Size = 10; $style.Font.Color = 0
  $style.ParagraphFormat.SpaceBefore = 0; $style.ParagraphFormat.SpaceAfter = 0
  $style.ParagraphFormat.LineSpacingRule = 0
 }
 foreach ($table in $document.Tables) {
  $table.Range.Font.Name = 'Calibri'; $table.Range.Font.Size = 9
  $table.Range.ParagraphFormat.SpaceBefore = 0; $table.Range.ParagraphFormat.SpaceAfter = 0
  $table.AutoFitBehavior(2)
 }
 $footer = $document.Sections.Item(1).Footers.Item(1)
 $footer.Range.Text = 'Page '
 $footer.Range.ParagraphFormat.Alignment = 1
 $footer.Range.Font.Name = 'Calibri'; $footer.Range.Font.Size = 9
 $pageRange = $footer.Range.Duplicate; $pageRange.End = $pageRange.End - 1; $pageRange.Collapse(0)
 $null = $document.Fields.Add($pageRange,33)
 $document.Content.Font.Color = 0
 $document.Repaginate(); $toc.Update(); $document.Repaginate(); $toc.UpdatePageNumbers()
 $document.Content.Font.Color = 0
 $document.Save()
 $document.ExportAsFixedFormat($pdfPath,17)
 Write-Output ('PAGES=' + $document.ComputeStatistics(2))
 Write-Output ('TOC=' + $toc.Range.Text)
 $document.Close(0)
} finally { $wordApp.Quit() }
