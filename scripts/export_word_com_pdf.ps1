$ErrorActionPreference = "Stop"
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8

# Ensure no lingering headless WINWORD before starting
Stop-Process -Name WINWORD -Force -ErrorAction SilentlyContinue
Start-Sleep -Milliseconds 300

$root       = Split-Path -Parent $PSScriptRoot
$mainDocx   = Join-Path $root "reports\BaoCao_DoAnCoSoNganh_66134107_NguyenMinhTri.docx"
$mainPdf    = Join-Path $root "reports\BaoCao_DoAnCoSoNganh_66134107_NguyenMinhTri.pdf"
$prelimDocx = Join-Path $root "reports\BaoCao_TienDo_SoBo_15_12_2026.docx"
$prelimPdf  = Join-Path $root "reports\BaoCao_TienDo_SoBo_15_12_2026.pdf"

$word = $null
try {
    $word = New-Object -ComObject Word.Application
    $word.Visible = $false
    $word.DisplayAlerts = 0  # wdAlertsNone

    # 1. Unified 4-Chapter Report
    Write-Host "[WORD-COM] Opening $mainDocx ..."
    $doc = $word.Documents.Open($mainDocx)
    $tmpMainDocx = Join-Path $root "reports\_tmp_unified_saved.docx"
    try {
        # Pass 1: Repaginate and update TOC + all bookmark PAGEREF fields
        $doc.Repaginate()
        foreach ($toc in $doc.TablesOfContents) { $toc.Update() }
        $null = $doc.Fields.Update()

        # Pass 2: Re-update after TOC & LOF/LOT pagination settles
        $doc.Repaginate()
        foreach ($toc in $doc.TablesOfContents) { $toc.Update() }
        $null = $doc.Fields.Update()

        # Force 100% #000000 black Times New Roman compact single-spaced across TOCs so TOC fits on 1 page
        foreach ($toc in $doc.TablesOfContents) {
            $rng = $toc.Range
            $rng.Font.Name = "Times New Roman"
            $rng.Font.Size = 11
            $rng.Font.Color = 0       # wdColorBlack (#000000)
            $rng.Font.Underline = 0   # wdUnderlineNone
            $rng.ParagraphFormat.SpaceBefore = 0.5
            $rng.ParagraphFormat.SpaceAfter = 1.0
            $rng.ParagraphFormat.LineSpacingRule = 0  # wdLineSpaceSingle
        }
        $doc.Repaginate()
        $null = $doc.Fields.Update()

        $doc.Repaginate()
        $totalPages = $doc.ComputeStatistics(2) # wdStatisticPages

        if ($doc.TablesOfContents.Count -ge 1) {
            $tocText = $doc.TablesOfContents.Item(1).Range.Text
            Write-Host "[TOC-LANDMARKS] Extracted directly from updated Word TOC:"
            $ch1Logical = 0
            $refLogical = 0
            foreach ($line in ($tocText -split "`r")) {
                $clean = $line.Trim()
                if ($clean -match '^(DANH M\u1EE4C|PH\u1EA6N M\u1EDE \u0110\u1EA6U|CH\u01AF\u01A0NG \d|T\u00C0I LI\u1EC6U THAM KH\u1EA2O|PH\u1EE4 L\u1EE4C [123ABC])') {
                    Write-Host "  $clean"
                    if ($clean -match '^CH\u01AF\u01A0NG 1\..*\t(\d+)$') { $ch1Logical = [int]$Matches[1] }
                    if ($clean -match '^T\u00C0I LI\u1EC6U THAM KH\u1EA2O.*\t(\d+)$') { $refLogical = [int]$Matches[1] }
                }
            }
            if ($ch1Logical -gt 0 -and $refLogical -gt $ch1Logical) {
                $mainBodyPages = $refLogical - $ch1Logical
                Write-Host "[SUMMARY] Chapters 1..4 Main Body Pages = $mainBodyPages pages (Arabic 1..$($refLogical - 1)) | Total PDF Pages = $totalPages pages"
            }
        }

        # Export native PDF via wdFormatPDF = 17 (fast internal Office PDF engine)
        if (Test-Path -LiteralPath $mainPdf) { Remove-Item -LiteralPath $mainPdf -Force }
        $doc.SaveAs2([string]$mainPdf, 17)
        $pdfSize = (Get-Item -LiteralPath $mainPdf).Length
        Write-Host "[EXPORT-OK] Main PDF: $mainPdf ($pdfSize bytes, $totalPages pages)"

        # Save updated DOCX via wdFormatXMLDocument = 16
        if (Test-Path -LiteralPath $tmpMainDocx) { Remove-Item -LiteralPath $tmpMainDocx -Force }
        $doc.SaveAs2([string]$tmpMainDocx, 16)
    }
    finally {
        $doNotSave = [ref]0
        $doc.Close($doNotSave)
        [void][System.Runtime.InteropServices.Marshal]::ReleaseComObject($doc)
    }

    if (Test-Path -LiteralPath $tmpMainDocx) {
        Move-Item -LiteralPath $tmpMainDocx -Destination $mainDocx -Force
        Write-Host "[SAVE-OK] Updated TOC saved into $mainDocx"
    }

    # 2. Preliminary Progress Report DOCX -> PDF
    if (Test-Path -LiteralPath $prelimDocx) {
        Write-Host "[WORD-COM] Exporting $prelimDocx -> PDF ..."
        $pdoc = $word.Documents.Open($prelimDocx)
        try {
            $pdoc.Repaginate()
            $pPages = $pdoc.ComputeStatistics(2)
            if (Test-Path -LiteralPath $prelimPdf) { Remove-Item -LiteralPath $prelimPdf -Force }
            $pdoc.SaveAs2([string]$prelimPdf, 17)
            $pSize = (Get-Item -LiteralPath $prelimPdf).Length
            Write-Host "[EXPORT-OK] Preliminary PDF: $prelimPdf ($pSize bytes, $pPages pages)"
        }
        finally {
            $doNotSave2 = [ref]0
            $pdoc.Close($doNotSave2)
            [void][System.Runtime.InteropServices.Marshal]::ReleaseComObject($pdoc)
        }
    }
}
finally {
    if ($null -ne $word) {
        try {
            $quitNoSave = [ref]0
            $word.Quit($quitNoSave)
        } catch {}
        [void][System.Runtime.InteropServices.Marshal]::ReleaseComObject($word)
    }
    [GC]::Collect()
    [GC]::WaitForPendingFinalizers()
    [GC]::Collect()
}
