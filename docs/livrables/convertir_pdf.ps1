# Met à jour les champs (sommaire, numéros de page) avec Word puis enregistre le .docx et un .pdf.
# Usage : powershell -File docs\livrables\convertir_pdf.ps1 <fichier.docx> [...]
param([Parameter(ValueFromRemainingArguments = $true)][string[]]$Fichiers)
$word = New-Object -ComObject Word.Application
$word.Visible = $false
$word.DisplayAlerts = 0
try {
  foreach ($f in $Fichiers) {
    $chemin = (Resolve-Path $f).Path
    $doc = $word.Documents.Open($chemin)
    foreach ($t in $doc.TablesOfContents) { $t.Update() }
    $doc.Fields.Update() | Out-Null
    $doc.Save()
    $pdf = [IO.Path]::ChangeExtension($chemin, ".pdf")
    $doc.SaveAs2([ref]$pdf, [ref]17)
    $doc.Close([ref]0)
    Write-Output $pdf
  }
} finally { $word.Quit() }
