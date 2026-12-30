// Regenerates src/api/schema.d.ts from the management router's OpenAPI document.
import { execFileSync } from 'node:child_process'
import { existsSync, mkdtempSync, writeFileSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { dirname, join, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'

const here = dirname(fileURLToPath(import.meta.url))
const webui = resolve(here, '..')
const repo = resolve(webui, '..')
const pythonCandidates = [
  join(repo, 'venv', 'Scripts', 'python.exe'),
  join(repo, 'venv', 'bin', 'python'),
]
const python =
  process.env.SPARROW_PYTHON?.trim() ||
  pythonCandidates.find((candidate) => existsSync(candidate)) ||
  (process.platform === 'win32' ? 'python' : 'python3')

const dump = `
import json, sys
from fastapi import FastAPI
from src.management_api.router import create_management_router
app = FastAPI(title="Sparrow Management API", version="v1")
app.include_router(create_management_router())
json.dump(app.openapi(), sys.stdout)
`
const spec = execFileSync(python, ['-c', dump], { cwd: repo, maxBuffer: 64 * 1024 * 1024 })
const dir = mkdtempSync(join(tmpdir(), 'sparrow-openapi-'))
const specPath = join(dir, 'openapi.json')
writeFileSync(specPath, spec)
const openapiTypescript = join(
  webui,
  'node_modules',
  '.bin',
  process.platform === 'win32' ? 'openapi-typescript.cmd' : 'openapi-typescript',
)
execFileSync(
  openapiTypescript,
  [specPath, '-o', join(webui, 'src/api/schema.d.ts')],
  { stdio: 'inherit', shell: process.platform === 'win32' },
)
