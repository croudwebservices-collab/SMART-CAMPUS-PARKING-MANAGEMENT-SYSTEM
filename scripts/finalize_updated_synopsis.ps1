$ErrorActionPreference='Stop'
$path=[IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..\project_diagrams\Synopsis-MCA_Updated.docx'))
$wordApp=New-Object -ComObject Word.Application
$wordApp.Visible=$false; $wordApp.DisplayAlerts=0
try {
 $document=$wordApp.Documents.Open($path)
 $range=$document.Content.Duplicate; $range.Find.ClearFormatting()
 if (-not $range.Find.Execute('TOC_PLACEHOLDER')) { throw 'TOC placeholder missing' }
 $range.Text=''
 $toc=$document.TablesOfContents.Add($range,$true,1,3,$false,'',$true,$true,'',$true,$true,$true)
 foreach ($styleId in @(-20,-21,-22)) {
  $style=$document.Styles.Item($styleId); $style.Font.Name='Calibri'; $style.Font.Size=10; $style.Font.Color=0
  $style.ParagraphFormat.SpaceBefore=0; $style.ParagraphFormat.SpaceAfter=1; $style.ParagraphFormat.LineSpacingRule=0
 }
 $document.Content.Font.Color=0; $document.Content.Font.Name="Calibri"
 $document.Repaginate(); $toc.Update(); $document.Repaginate(); $toc.UpdatePageNumbers()
 $document.Content.Font.Color=0; $document.Content.Font.Name="Calibri"
 $document.Save(); $document.ExportAsFixedFormat([IO.Path]::ChangeExtension($path,'.pdf'),17)
 Write-Output ('PAGES='+$document.ComputeStatistics(2))
 $toc.Range.Text | Set-Content (Join-Path $PSScriptRoot '..\.artifacts\synopsis_update\toc.txt') -Encoding UTF8
 $document.Close(0)
} finally { $wordApp.Quit() }
