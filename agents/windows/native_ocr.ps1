param(
    [Parameter(Mandatory=$true)]
    [string]$ImagePath
)

$ErrorActionPreference = "Stop"

[Console]::OutputEncoding = [System.Text.Encoding]::UTF8

Add-Type -AssemblyName System.Runtime.WindowsRuntime

$null = [Windows.Storage.StorageFile, Windows.Storage, ContentType=WindowsRuntime]
$null = [Windows.Storage.Streams.IRandomAccessStream, Windows.Storage.Streams, ContentType=WindowsRuntime]
$null = [Windows.Graphics.Imaging.BitmapDecoder, Windows.Graphics.Imaging, ContentType=WindowsRuntime]
$null = [Windows.Graphics.Imaging.SoftwareBitmap, Windows.Graphics.Imaging, ContentType=WindowsRuntime]
$null = [Windows.Media.Ocr.OcrEngine, Windows.Foundation, ContentType=WindowsRuntime]
$null = [Windows.Media.Ocr.OcrResult, Windows.Foundation, ContentType=WindowsRuntime]
$null = [Windows.Globalization.Language, Windows.Foundation, ContentType=WindowsRuntime]

$asTask = [System.WindowsRuntimeSystemExtensions].GetMethods() |
    Where-Object {
        $_.Name -eq "AsTask" -and
        $_.IsGenericMethodDefinition -and
        $_.GetParameters().Count -eq 1 -and
        $_.GetGenericArguments().Count -eq 1 -and
        $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1'
    } |
    Select-Object -First 1

function Await-Operation($Operation, $ResultType) {
    $method = $asTask.MakeGenericMethod($ResultType)
    $task = $method.Invoke($null, @($Operation))

    if (-not $task.Wait(15000)) {
        throw "OCR operation timed out"
    }

    return $task.Result
}

$stream = $null
$bitmap = $null

try {
    $file = Await-Operation (
        [Windows.Storage.StorageFile]::GetFileFromPathAsync($ImagePath)
    ) ([Windows.Storage.StorageFile])

    $stream = Await-Operation (
        $file.OpenAsync([Windows.Storage.FileAccessMode]::Read)
    ) ([Windows.Storage.Streams.IRandomAccessStream])

    $decoder = Await-Operation (
        [Windows.Graphics.Imaging.BitmapDecoder]::CreateAsync($stream)
    ) ([Windows.Graphics.Imaging.BitmapDecoder])

    $bitmap = Await-Operation (
        $decoder.GetSoftwareBitmapAsync()
    ) ([Windows.Graphics.Imaging.SoftwareBitmap])

    $language = [Windows.Globalization.Language]::new("en-US")

    $engine = [Windows.Media.Ocr.OcrEngine]::TryCreateFromLanguage(
        $language
    )

    if ($null -eq $engine) {
        throw "English OCR unavailable"
    }

    $result = Await-Operation (
        $engine.RecognizeAsync($bitmap)
    ) ([Windows.Media.Ocr.OcrResult])

    $lines = @(
        foreach ($line in $result.Lines) {
            $words = @(
                foreach ($word in $line.Words) {
                    $rect = $word.BoundingRect

                    @{
                        text = $word.Text
                        x = $rect.X
                        y = $rect.Y
                        width = $rect.Width
                        height = $rect.Height
                    }
                }
            )

            @{
                text = $line.Text
                words = $words
            }
        }
    )

    @{
        text = $result.Text
        language = $engine.RecognizerLanguage.LanguageTag
        lines = $lines
    } | ConvertTo-Json -Depth 8 -Compress
}
finally {
    if ($null -ne $bitmap) {
        $bitmap.Dispose()
    }

    if ($null -ne $stream) {
        $stream.Dispose()
    }
}
