$ErrorActionPreference = 'Stop'
$web = 'http://127.0.0.1:3000'
$api = 'http://127.0.0.1:8000'

$ready = Invoke-RestMethod "$web/api/ready" -TimeoutSec 10
if ($ready.status -ne 'ready') { throw 'The frontend proxy did not report API readiness.' }
$health = Invoke-RestMethod "$web/api/health" -TimeoutSec 10
if ($health.database_backend -ne 'mysql') { throw 'The API is not connected to MySQL.' }
$homePage = Invoke-WebRequest -UseBasicParsing $web -TimeoutSec 10
$apiDocs = Invoke-WebRequest -UseBasicParsing "$api/docs" -TimeoutSec 10
if ($homePage.StatusCode -ne 200 -or $apiDocs.StatusCode -ne 200) {
    throw 'The frontend or API documentation did not return HTTP 200.'
}
Write-Output "Veriflow: $web/"
Write-Output "OpenAPI: $api/docs"
Write-Output "Database: MySQL. Active model: $($health.active_model_version)"
