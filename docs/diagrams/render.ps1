param(
    [Parameter(Mandatory)][string]$PlantUmlJar,
    [Parameter(Mandatory)][string]$SharpModule
)

$ErrorActionPreference = 'Stop'
$jar = (Resolve-Path -LiteralPath $PlantUmlJar).Path
$sharp = (Resolve-Path -LiteralPath $SharpModule).Path
$svg = Join-Path $PSScriptRoot 'svg'
$png = Join-Path $PSScriptRoot 'png'
$repo = (Resolve-Path (Join-Path $PSScriptRoot '..\..')).Path
$python = Join-Path $repo '.venv\Scripts\python.exe'
New-Item -ItemType Directory -Path $svg, $png -Force | Out-Null

& $python (Join-Path $PSScriptRoot 'source/draw_models.py')
if ($LASTEXITCODE -ne 0) { throw 'SVG generation failed' }

& java '-Djava.awt.headless=true' -jar $jar -charset UTF-8 -failfast2 -tsvg -o $svg (Join-Path $PSScriptRoot 'source/sequence_issue.puml')
if ($LASTEXITCODE -ne 0) { throw 'PlantUML rendering failed' }

$rasterize = @'
const fs = require('node:fs');
const path = require('node:path');
const sharp = require(process.argv[2]);
const [svg, png] = process.argv.slice(3);
const names = ['use_case', 'class_diagram', 'er_diagram', 'sequence_issue',
  'class_tariffs_and_facade', 'class_domain_and_state', 'class_report_factory'];

async function render() {
  // PlantUML supplies a CSS background. A rectangle also works in SVG rasterizers.
  const sequence = path.join(svg, 'sequence_issue.svg');
  const sequenceSvg = fs.readFileSync(sequence, 'utf8');
  fs.writeFileSync(sequence, sequenceSvg.replace('<defs/>',
    '<defs/><rect width="100%" height="100%" fill="white"/>'));
  for (const name of names) {
    const input = path.join(svg, name + '.svg');
    if (!fs.existsSync(input)) throw new Error('Missing ' + input);
    const result = await sharp(input, {density: 300})
      .resize({width: name === 'class_report_factory' ? 1700 : 3300})
      .flatten({background: 'white'}).png()
      .toFile(path.join(png, name + '.png'));
    console.log(name + ' ' + result.width + ' × ' + result.height);
  }
}
render().catch(error => { console.error(error.message); process.exitCode = 1; });
'@
$rasterize | node - $sharp $svg $png
if ($LASTEXITCODE -ne 0) { throw 'PNG rendering failed' }
