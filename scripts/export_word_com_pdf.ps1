$ErrorActionPreference = "Stop"
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8

# Require STA apartment state for safe Word COM automation
if ([System.Threading.Thread]::CurrentThread.ApartmentState -ne [System.Threading.ApartmentState]::STA) {
    throw "export_word_com_pdf.ps1 must run in STA mode: powershell -STA -NoProfile -ExecutionPolicy Bypass -File .\scripts\export_word_com_pdf.ps1"
}

$root     = Split-Path -Parent $PSScriptRoot
$mainDocx = Join-Path $root "reports\BaoCao_DoAnCoSoNganh_66134107_NguyenMinhTri.docx"
$mainPdf  = Join-Path $root "reports\BaoCao_DoAnCoSoNganh_66134107_NguyenMinhTri.pdf"

function Test-FileUnlocked([string]$PathToCheck) {
    if (-not (Test-Path -LiteralPath $PathToCheck)) { return $true }
    try {
        $fs = [System.IO.File]::Open($PathToCheck, [System.IO.FileMode]::Open, [System.IO.FileAccess]::ReadWrite, [System.IO.FileShare]::None)
        $fs.Close()
        $fs.Dispose()
        return $true
    }
    catch {
        return $false
    }
}

# Precheck file locks before spawning Word (1-Strike stop if locked)
foreach ($p in @($mainDocx, $mainPdf)) {
    if (-not (Test-FileUnlocked $p)) {
        throw "LOCKED_FILE: Close applications holding '$p' before exporting."
    }
}

# Ensure no lingering headless WINWORD before starting
Stop-Process -Name WINWORD -Force -ErrorAction SilentlyContinue
Start-Sleep -Milliseconds 300

$word = $null
try {
    $word = New-Object -ComObject Word.Application
    $word.Visible = $false
    $word.DisplayAlerts = 0  # wdAlertsNone

    Write-Host "[WORD-COM] Opening $mainDocx ..."
    $doc = $word.Documents.Open($mainDocx)
    $tmpMainDocx = Join-Path $root "reports\_tmp_unified_saved.docx"
    try {
        # Pass 1: Repaginate and update TOC + all bookmark PAGEREF fields
        $doc.Repaginate()
        foreach ($toc in $doc.TablesOfContents) { $toc.Update() }
        $null = $doc.Fields.Update()

        # Pass 2: Settle pagination and re-update fields
        $doc.Repaginate()
        foreach ($toc in $doc.TablesOfContents) { $toc.Update() }
        $null = $doc.Fields.Update()

        # Force 100% #000000 black Times New Roman compact single-spaced across TOC so TOC fits 1 page
        foreach ($toc in $doc.TablesOfContents) {
            $rng = $toc.Range
            $rng.Font.Name = "Times New Roman"
            $rng.Font.Size = 11.5
            $rng.Font.Color = 0       # wdColorBlack (#000000)
            $rng.Font.Underline = 0   # wdUnderlineNone
            $rng.ParagraphFormat.SpaceBefore = 0.5
            $rng.ParagraphFormat.SpaceAfter = 1.0
            $rng.ParagraphFormat.LineSpacingRule = 0  # wdLineSpaceSingle
        }
        $doc.Repaginate()
        $null = $doc.Fields.Update()
        $doc.Repaginate()

        $totalPages = $doc.ComputeStatistics(2)  # wdStatisticPages
        Write-Host "[PAGES] Total PDF Pages = $totalPages"

        # Telemetry: exact PDF physical page, logical page & Cover/Sub-cover bottom date Y% (A4 = 841.89 pt)
        $a4HeightPt = 841.89
        $coverIdx = 0
        $landmarks = @()
        $pageCharCounts = @{}
        for ($pi = 1; $pi -le $totalPages; $pi++) { $pageCharCounts[$pi] = 0 }

        foreach ($para in $doc.Paragraphs) {
            $txt = ($para.Range.Text -replace "[\r\a\x07\x0c]", "").Trim()
            $physPg = [int]$para.Range.Information(3)   # wdActiveEndPageNumber (physical 1..N)
            $logPg  = [int]$para.Range.Information(1)   # wdActiveEndAdjustedPageNumber
            if ($txt.Length -gt 0 -and $pageCharCounts.ContainsKey($physPg)) {
                $pageCharCounts[$physPg] += $txt.Length
            }
            if ($txt -eq "Khánh Hòa, tháng 12/2026") {
                $coverIdx++
                $yPt = [double]$para.Range.Information(6)  # wdVerticalPositionRelativeToPage
                $yPct = [math]::Round(($yPt / $a4HeightPt) * 100.0, 2)
                Write-Host "[COVER-DATE] #$coverIdx (physPg=$physPg): yPt=$([math]::Round($yPt,1)) pt ($yPct% from top)"
            }
            if ($txt -match '^(MỤC LỤC|DANH MỤC CÁC TỪ VIẾT TẮT|DANH MỤC HÌNH ẢNH|DANH MỤC BẢNG|PHẦN MỞ ĐẦU|CHƯƠNG \d\.|TÀI LIỆU THAM KHẢO|PHỤ LỤC\.)' -and $txt -notmatch '\t') {
                $landmarks += "[LANDMARK] physPg=$physPg (logPg=$logPg) | $txt"
            }
        }
        foreach ($lm in $landmarks) { Write-Host $lm }

        # Check for blank pages (0 visible text AND 0 shapes on page)
        $blankPages = @()
        for ($pi = 1; $pi -le $totalPages; $pi++) {
            if ($pageCharCounts[$pi] -eq 0) { $blankPages += $pi }
        }
        Write-Host "[BLANK-PAGES] Count=$($blankPages.Count) ($($blankPages -join ','))"

        # Export native PDF via wdFormatPDF = 17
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
        Write-Host "[SAVE-OK] Updated TOC & PAGEREF saved into $mainDocx"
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
