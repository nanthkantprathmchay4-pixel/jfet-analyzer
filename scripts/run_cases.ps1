# รันเคสทดสอบจริงของ Lab 05 แล้วบันทึกผลลง docs/run_output.txt
# ใช้: powershell -ExecutionPolicy Bypass -File scripts\run_cases.ps1
# หมายเหตุ: ใช้ cmd redirect เพื่อให้ stdout/stderr (UTF-8) เขียนลงไฟล์ตรง ๆ
#           ไม่ผ่าน pipeline ของ PowerShell ซึ่งจะแปลงรหัสอักขระไทยเป็น mojibake

$py = Resolve-Path ".\.venv\Scripts\python.exe"
$log = Join-Path (Get-Location) "docs\run_output.txt"

"=== jfet-analyzer real runs (Python 3.15.2, matplotlib 3.11.2) ===" | Set-Content $log -Encoding utf8

$cases = @(
    @{ id = "J1";  args = "--idss 8 --vp=-4 --vdd 15 --rd 2 --rs 1 --vgs=-0" },
    @{ id = "J2";  args = "--idss 8 --vp=-4 --vdd 15 --rd 2 --rs 1 --vgs=-4" },
    @{ id = "J3";  args = "--idss 8 --vp=-4 --vdd 15 --rd 2 --rs 1 --vgs=-2" },
    @{ id = "J4";  args = "--idss 8 --vp=-4 --vdd 15 --rd 2 --rs 1" },
    @{ id = "J5";  args = "--idss 8 --vp=-4 --vdd 6  --rd 2 --rs 1" },
    @{ id = "J6a"; args = "--idss 8 --vp 4  --vdd 15 --rd 2 --rs 1" },
    @{ id = "J6b"; args = "--idss 8 --vp=-4 --vdd 15 --rd 2 --rs 1 --vgs 1" },
    @{ id = "X1";  args = "--idss 8 --vp=-4 --vdd 15 --rd 2 --rs 0" },
    @{ id = "J7";  args = "--idss 8 --vp -4 --vdd 15 --rd 2 --rs 1" }
)

foreach ($case in $cases) {
    "" | Add-Content $log -Encoding utf8
    "### $($case.id): python -m src.cli $($case.args)" | Add-Content $log -Encoding utf8
    cmd /c "`"$py`" -m src.cli $($case.args) >> `"$log`" 2>&1"
    "exit_code = $LASTEXITCODE" | Add-Content $log -Encoding utf8
    Write-Output "$($case.id) exit=$LASTEXITCODE"
}
