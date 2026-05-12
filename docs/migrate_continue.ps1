$src = "C:\Users\Administrator\.continue"
$dst = "D:\.continue"

robocopy $src $dst /E /COPYALL /R:1 /W:1 | Out-Null
Remove-Item -Recurse -Force $src
cmd /c mklink /J $src $dst
Write-Host "Done: $src -> $dst"