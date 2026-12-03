param([string]$JobFile)
$ErrorActionPreference='Stop'
Add-Type -AssemblyName System.Speech
$speaker=New-Object System.Speech.Synthesis.SpeechSynthesizer
try {
    if (!$JobFile) {
        [Console]::OutputEncoding=[Text.UTF8Encoding]::new($false)
        $speaker.GetInstalledVoices() | Where-Object Enabled | ForEach-Object { $_.VoiceInfo.Name }
    } else {
        $job=Get-Content -LiteralPath $JobFile -Raw -Encoding UTF8 | ConvertFrom-Json
        $speaker.SelectVoice($job.voice)
        $speaker.Rate=[Math]::Max(-10,[Math]::Min(10,[int][Math]::Round(6*($job.speed-1))))
        $speaker.SetOutputToWaveFile($job.output)
        $speaker.Speak([string]$job.text)
    }
} finally { $speaker.Dispose() }
