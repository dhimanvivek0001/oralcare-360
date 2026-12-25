$ErrorActionPreference = "Stop"
Remove-Item -Recurse -Force build\pkg -ErrorAction SilentlyContinue
New-Item -ItemType Directory -Force build\pkg | Out-Null

pip install --quiet --platform manylinux2014_aarch64 --implementation cp --python-version 3.13 --only-binary=:all: --target build\pkg jsonschema rfc3339-validator
if ($LASTEXITCODE -ne 0) { throw "pip install for Lambda failed" }

Copy-Item lambda_collector\handler.py build\pkg\
Copy-Item validator.py build\pkg\
Copy-Item -Recurse schemas build\pkg\schemas

python -c "import shutil; shutil.make_archive('build/collector', 'zip', 'build/pkg')"
Write-Host "Built build\collector.zip" -ForegroundColor Green
